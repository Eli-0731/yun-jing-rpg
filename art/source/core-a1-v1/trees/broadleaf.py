# TR21 黃綠闊葉樹（BL_KIND=B）／TR22 圓冠中型樹（BL_KIND=M）——D2 設定圖 V1–V6 裡的兩種闊葉樹
#   BL_KIND=B blender -b --factory-startup -P broadleaf.py -- <tag> [quick] [seed] [save] [norender]
#   樹形用 tree_gen（天空島做法）；樹皮用掃描樹皮推進幾何（godtree_base.tube 的材質）
import os, sys, math, random
from mathutils import Vector, noise

KIND = os.environ.get('BL_KIND', 'B')
if os.environ.get('JV') == 'S':
    for k_, v_ in (('GT_BARK', 'jolcham_oak_bark_01'), ('GT_PT', '1'), ('GT_STEP', '.02'), ('GT_AMP', '.035')): os.environ.setdefault(k_, v_)
BASE = 'D:/chengtian/4-素材與快取/bark-sample/godtree_base.py'
src = open(BASE, encoding='utf-8').read()
exec(compile(src.split('# ---------------- 樹幹')[0], BASE, 'exec'))
SEED = int([a for a in ARGS if a.isdigit()][0]) if any(a.isdigit() for a in ARGS) else (11 if KIND == 'B' else 21)
noise.seed_set(SEED)
tail = src[src.index('# ---------------- 地面'):]
SPEC = {
    # 高、主幹半徑、葉片半長、調色盤（深→亮）
    'B': dict(H=16.0, TR=.50, LL=(.08, .12),
              PAL=((.04, .065, .018), (.09, .13, .03), (.18, .23, .05), (.32, .36, .07), (.45, .46, .10))),   # 黃綠偏飽和，不要奶白
    'M': dict(H=11.0, TR=.34, LL=(.07, .10),
              PAL=((.020, .050, .022), (.040, .090, .035), (.075, .150, .055), (.14, .23, .08), (.24, .33, .12))),
    # TR04 楓（12/06 核心示範版）：寬展分層樹冠、掃描楓葉照片卡 LeafSet027
    'J': dict(H=14.0 if os.environ.get('JV') == 'C' else 8.5 if os.environ.get('JV') == 'P' else 10.0, TR=.36 if os.environ.get('JV') in ('B', 'C') else .30 if os.environ.get('JV') == 'P' else .32, LL=(.085, .11) if os.environ.get('JV') == 'C' else (.065, .085),
              PAL=((.30, .05, .03), (.45, .09, .04), (.60, .16, .06), (.72, .26, .08), (.80, .38, .12))),
}[KIND]
if KIND == 'J' and os.environ.get('JV') == 'S':   # 12/17 桑樹：使用者說拳桑版（broadleaf_mb2.py）超級醜，改自然老桑樹：矮幹、低分叉、開展圓冠、葉密
    SPEC.update(H=6.6, TR=.27, LL=(.05, .078))
# 12/17 村東：JX=Y 柚子樹（矮圓冠、深綠亮葉、黃綠大果）、JX=F 木芙蓉（叢生灌木狀、掌裂葉、粉紅重瓣大花）
JX = os.environ.get('JX', '') if KIND == 'J' and os.environ.get('JV') == 'S' else ''
if JX == 'Y': SPEC.update(H=5.4, TR=.17, LL=(.062, .092))
# 12/17 野樹林：JX=W（WV=1 寬冠、2 高冠、3 偏黃）取代近看很糟的 TR03_B_Camphor
WV = int(os.environ.get('WV', '1'))
if JX == 'W': SPEC.update(H=12.5, TR=.40, LL=(.075, .115))
if JX == 'F': SPEC.update(H=4.0, TR=.09, LL=(.055, .085))
LS_ = ('(.15 if level == 4 else .21)' if JX == 'F' else '(.05 if level == 4 else .07)' if JX == 'W' else '(.032 if level == 4 else .045)' if JX == 'Y' else '(.028 if level == 4 else .04)')
TH = SPEC['H']


def gh(x, y):
    return fb((x, y, 0), .05, 3) * .4


_TG = 'D:/chengtian/4-素材與快取/bark-sample/tree_gen.py'   # 12/17 從暫存區搬過來
code = open(_TG, encoding='utf-8').read()
lm_src = code[code.index('def leaf_material'):code.index('def scene_and_render')]
code = code[:code.index('def bark_material')] + lm_src
code = code.replace("(.02 if level == 4 else .045)", LS_ if os.environ.get('JV') == 'S' else "(.013 if level == 4 else .03)")
JV = os.environ.get('JV', 'A')   # A＝村口楓（AI 圖 6）、B＝溪邊斜生楓（AI 圖 4）
if KIND == 'J':
    # 12/07 使用者從 AI 圖挑 4 跟 6：粗壯微 S 形的主幹，約 2.5 m 分成 4–6 根主枝，主枝彎彎地往上往外撐開，
    # 樹冠比高還寬、一團團有空隙；B 版樹幹斜向一邊（溪），長枝往那邊拱出去下垂
    rep = [("kids = {0: 10, 1: 6,", "kids = {0: 6, 1: 7,"),
           ("spread = math.radians({0: rr.uniform(52, 78), 1: rr.uniform(36, 62),", "spread = math.radians({0: rr.uniform(38, 62), 1: rr.uniform(36, 58),"),
           ("if level == 0: spread *= (.55 + .45 * (1 - (t - t0) / (1 - t0)))", "if level == 0: spread *= (.75 + .25 * (1 - (t - t0) / (1 - t0)))"),
           ("cl = length * {0: rr.uniform(1.15, 1.4),", "cl = length * {0: rr.uniform(1.3, 1.6),"),
           ("cr = r_here * {0: rr.uniform(.42, .58),", "cr = r_here * {0: rr.uniform(.6, .74),"),
           ("elif level == 1: trop = UP * (.20 - .36 * t)", "elif level == 1: trop = UP * (.22 - .44 * t)" if JV in ('A', 'P', 'S') else "elif level == 1: trop = UP * (.14 - .6 * t)"),
           ("elif level == 2: trop = UP * (.10 - .2 * t)", "elif level == 2: trop = UP * (.04 - .2 * t)"),
           ("else: trop = UP * (-.05 - .22 * t)", "else: trop = UP * (.02 - .1 * t)"),
           ("* (.16 if level == 0 else .3 if level == 1 else .38)", "* (.14 if level == 0 else .28 if level == 1 else .3)")]
    if JV == 'B':   # 溪邊楓：小枝整串往下垂
        rep = [(a_, b_.replace("UP * (.04 - .2 * t)", "UP * (-.1 - .4 * t)").replace("UP * (.02 - .1 * t)", "UP * (-.12 - .3 * t)")) for a_, b_ in rep]
    for a_, b_ in rep:
        assert a_ in code, a_
        code = code.replace(a_, b_)
if KIND == 'M':
    # 圓冠：枝開角小一點、側枝短一點，樹冠收成圓團
    code = code.replace("cl = length * {0: rr.uniform(1.15, 1.4),", "cl = length * {0: rr.uniform(.95, 1.15),")
    code = code.replace("elif level == 1: trop = UP * (.20 - .36 * t)", "elif level == 1: trop = UP * (.24 - .30 * t)")
sv = sys.argv
sys.argv = ['x', '--', '.', str(SEED)]
TG = {}
exec(compile(code, _TG, 'exec'), TG)
sys.argv = sv
TG['noise'].seed_set(SEED)
TG['R'].seed(SEED)
TG.update(HEIGHT=TH, TRUNK_R=SPEC['TR'], LEAF_LEN=SPEC['LL'], PALETTE=SPEC['PAL'])
if KIND != 'J':
    TG['grow'](Vector((0, 0, -.3)), Vector((.08, .03, 1)), TH * (.5 if KIND == 'B' else .42), SPEC['TR'], 0, SEED)
else:
    # 12/07 照 AI 圖 6（A 村口楓）／圖 4（B 溪邊斜生楓）手擺主幹＋主枝骨架；小枝、葉子再用 tree_gen 長
    def crspline(ctrl, n, wob, sd):
        P_ = [Vector(c) for c in ctrl]; P_ = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]
        out = []; rw = random.Random(sd)
        for i in range(1, len(P_) - 2):
            for k in range(n):
                t = k / n; p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
                q = .5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
                out.append(q)
        out.append(Vector(ctrl[-1]))
        off = Vector((rw.uniform(-50, 50), rw.uniform(-50, 50), rw.uniform(-50, 50)))
        return [q + noise.noise_vector(off + q * .6) * wob * min(1, i / 3) for i, q in enumerate(out)]
    if JV == 'P':
        # 12/16 柿子樹（村裡第一棵果樹）：粗短微彎的幹，約 1.8 m 分成 5 根主枝，往上往外斜 40–50°、有點之字形；
        # 樹冠圓頭、和高差不多寬（約 8 m）；枝梢被果實壓得微微下垂
        TRUNK = [(0, 0, -.3), (.15, .05, .9), (.05, .1, 1.7), (.12, .08, 2.1)]
        LIMBS = [
            ([(.1, .05, 1.9), (-1.0, .3, 3.0), (-2.2, .6, 4.4), (-3.4, .7, 5.0), (-4.1, .6, 4.9)], .17),
            ([(.1, .1, 2.0), (-.4, -1.0, 3.3), (-1.0, -2.2, 4.9), (-1.6, -3.0, 5.9)], .16),
            ([(.15, .1, 2.0), (.3, .2, 3.8), (.1, .4, 5.6), (.3, .2, 7.4)], .18),
            ([(.15, .05, 1.9), (1.2, -.6, 3.1), (2.5, -1.3, 4.6), (3.4, -1.7, 5.4)], .16),
            ([(.1, .1, 1.8), (1.1, 1.0, 2.9), (2.3, 2.1, 4.2), (3.0, 2.9, 4.9), (3.6, 3.2, 4.8)], .15)]
    elif JV == 'S':
        TRUNK = [(0, 0, -.6), (0, 0, .0), (.07, .02, .6), (.03, .05, 1.15), (.08, .05, 1.6), (.08, .06, 1.95)]
        LIMBS = [   # 低低分叉，先往外撐再往上翹，高低長短不齊，中間不要一根獨大
            ([(.04, .04, .95), (-.14, .07, 1.5), (-.80, .15, 2.2), (-1.65, .45, 3.05), (-2.45, .55, 4.15), (-2.9, .5, 4.9)], .155),
            ([(.05, .03, 1.0), (.0, -.15, 1.55), (-.25, -.85, 2.35), (-.75, -1.75, 3.3), (-1.0, -2.5, 4.4)], .14),
            ([(.08, .05, 1.3), (.06, .12, 2.1), (-.1, .3, 3.2), (.2, .35, 4.6), (.0, .25, 6.0)], .17),
            ([(.06, .04, .95), (.25, -.05, 1.5), (.95, -.35, 2.2), (1.85, -.95, 3.1), (2.5, -1.25, 4.3), (2.8, -1.5, 5.0)], .15),
            ([(.05, .05, .9), (.20, .20, 1.4), (.78, .78, 2.05), (1.55, 1.65, 2.8), (2.2, 2.3, 3.7), (2.6, 2.6, 4.3)], .135),
            ([(.05, .06, 1.0), (-.03, .22, 1.6), (-.45, 1.0, 2.5), (-.85, 2.0, 3.4), (-1.0, 2.7, 4.3)], .12),
            ([(.07, .05, 1.35), (-.2, -.05, 2.2), (-.8, -.35, 3.8), (-1.0, -.5, 5.5)], .12),
            ([(.08, .05, 1.35), (.32, .12, 2.2), (.95, .25, 3.8), (1.25, .2, 5.5)], .12)]
        if JX == 'Y':   # 柚子：比桑樹矮一截、冠較圓
            LIMBS = [([(c[0] * .82, c[1] * .82, c[2] * .80 + .12) for c in ctrl], r * .72) for ctrl, r in LIMBS]; TRUNK = [(c[0], c[1], c[2] * .86) for c in TRUNK]
        if JX == 'W':
            sx, sz = {1: (2.25, 1.75), 2: (1.65, 2.35), 3: (1.95, 2.0)}[WV]; rw0 = random.Random(SEED + 41); a0 = rw0.uniform(0, 6.28)   # 整副骨架轉向、每枝再各自偏一點
            def jit(ctrl):
                da = a0 + rw0.uniform(-.35, .35); m_ = rw0.uniform(.85, 1.12); mz = rw0.uniform(.90, 1.08); c_, s_ = math.cos(da), math.sin(da)
                return [((c[0] * c_ - c[1] * s_) * sx * m_, (c[0] * s_ + c[1] * c_) * sx * m_, (c[2] if i == 0 else ctrl[0][2] + (c[2] - ctrl[0][2]) * mz) * sz) for i, c in enumerate(ctrl)]
            LIMBS = [(jit(ctrl), r * 1.55) for ctrl, r in LIMBS]; TRUNK = [(c[0] * 2, c[1] * 2, c[2] * (sz if c[2] > 0 else 1)) for c in TRUNK]
        if JX == 'F':   # 木芙蓉：沒有主幹，七八根枝條從地面叢生、往外開
            rf0 = random.Random(SEED + 9); TRUNK = [(0, 0, -.5), (0, 0, -.2), (.01, 0, .02), (.02, .01, .16)]; LIMBS = []
            for k in range(13):
                a_ = k * 2.39996 + rf0.uniform(-.3, .3); o_ = (.2, .35, .6, .75, .9, 1.0, 1.1, 1.2, 1.25, 1.3, 1.3, 1.4, 1.45)[k] * rf0.uniform(.92, 1.08); h_ = 2.75 * math.sqrt(max(.2, 1 - (o_ / 1.9) ** 2)) * rf0.uniform(.9, 1.08); d_ = Vector((math.cos(a_), math.sin(a_), 0)); bx = d_ * rf0.uniform(.05, .13)
                LIMBS.append(([(bx.x, bx.y, -.25), (bx.x * 1.7, bx.y * 1.7, .35), tuple(d_ * o_ * .42 + Vector((0, 0, h_ * .45))), tuple(d_ * o_ * .78 + Vector((0, 0, h_ * .76))), tuple(d_ * o_ + Vector((0, 0, h_)))], rf0.uniform(.026, .038)))
    elif JV == 'A':
        TRUNK = [(0, 0, -.3), (.25, .05, 1.1), (-.12, 0, 2.0), (.08, .02, 2.8)]
        LIMBS = [  # 控制點（從分叉處出發），起點半徑
            ([(.0, .0, 2.7), (-1.4, .3, 3.9), (-3.4, .5, 4.9), (-5.6, .3, 5.2)], .2),
            ([(.0, .0, 2.8), (-.8, -.5, 4.4), (-2.1, -.9, 6.3), (-3.1, -1.3, 7.7)], .2),
            ([(.05, .0, 2.8), (.25, .3, 5.0), (.5, .5, 7.2), (.3, .6, 9.1)], .22),
            ([(.1, .0, 2.8), (1.0, -.4, 4.4), (2.5, -.7, 6.4), (3.6, -.9, 7.6)], .2),
            ([(.1, .0, 2.6), (1.6, .4, 3.8), (3.6, .8, 4.8), (5.7, 1.0, 5.1)], .18),
            ([(.0, .05, 2.7), (.2, 1.4, 4.1), (.4, 3.1, 5.5), (.5, 4.7, 6.1)], .17),
            ([(.0, -.05, 2.7), (-.2, -1.5, 4.0), (-.3, -3.2, 5.1), (-.3, -4.7, 5.5)], .17)]
    else:
        # B（12/07 使用者：完全不像圖 4）：粗幹從根就斜、上段轉直；樹冠是大傘往溪那邊伸很遠，
        # 長枝拱出去後整串往下垂成簾，也有一枝往回伸過樹幹
        TRUNK = [(0, 0, -.3), (.6, 0, 1.0), (1.2, .05, 2.3), (1.8, .1, 3.6), (2.45, .1, 4.7), (2.9, .1, 5.6)]   # 下段直直地斜（粗幹在急彎處會自己折出一圈圈皺褶）   # 12/07 改良：根部先站穩再順順地斜，不再一出土就折
        LIMBS = [
            ([(2.6, .1, 4.8), (1.8, .4, 6.6), (.6, .6, 7.6), (-.8, .6, 7.4)], .2),
            ([(2.9, .1, 5.5), (3.4, -.3, 7.6), (4.2, -.4, 8.8), (5.4, -.4, 8.9)], .2),
            ([(2.4, .1, 4.4), (4.4, .5, 6.3), (6.8, .8, 6.6), (9.0, 1.0, 5.6), (10.4, 1.1, 3.8)], .22),
            ([(2.7, .1, 5.0), (4.4, -1.4, 6.8), (6.6, -2.2, 7.0), (8.6, -2.6, 5.6), (9.6, -2.8, 3.6)], .19),
            ([(2.5, .1, 4.6), (4.0, 1.9, 6.2), (6.2, 3.0, 6.4), (8.0, 3.6, 5.0), (8.8, 3.8, 3.4)], .17),
            ([(2.2, .1, 4.0), (1.6, -1.6, 5.6), (.6, -2.6, 6.2)], .12)]
    if JV == 'C':
        # 加拿大糖楓／紅楓（12/07 使用者：「加拿大那種」）：直的單幹、主幹一路往上當中心，
        # 3 m 以上沿幹螺旋長出 10 根斜上 40–55° 的主枝，下長上短，樹冠是又滿又圓的卵形
        TRUNK = [(0, 0, -.3), (.1, .05, 3.0), (.05, .1, 7.0), (.15, .05, 11.0), (.1, 0, 13.6)]
        LIMBS = []; rc = random.Random(SEED + 21)
        for k in range(10):
            z = 3.0 + k * .78 + rc.uniform(-.2, .2); az = k * 2.39996 + rc.uniform(-.3, .3)
            d = Vector((math.cos(az), math.sin(az), 0)); up = math.radians(rc.uniform(38, 55) + k * 2.5)
            L = (7.4 - k * .55) * rc.uniform(.9, 1.1)
            b = Vector((0, 0, z)); c1 = b + (d * math.cos(up) + Vector((0, 0, math.sin(up)))) * L * .4
            c2 = c1 + (d * math.cos(up * 1.15) + Vector((0, 0, math.sin(up * 1.15)))) * L * .35
            c3 = c2 + (d * .8 + Vector((0, 0, .75))).normalized() * L * .3
            LIMBS.append(([tuple(b), tuple(c1), tuple(c2), tuple(c3)], .19 - k * .011))
    if JV == 'A':
        LIMBS = [([(c[0] * (1.3 if i else 1), c[1] * (1.3 if i else 1), c[2]) for i, c in enumerate(ctrl)], r) for ctrl, r in LIMBS]
    tp = crspline(TRUNK, 6, .1, SEED)
    TR0 = SPEC['TR']
    TG['branches'].append((0, tp, [max(.03, TR0 * (1.2 - 1.12 * (i / (len(tp) - 1)) ** .8)) if JV == 'C' else (TR0 * 1.3 * (1.25 - .6 * (i / (len(tp) - 1)) ** .6) * (1 + .45 * max(0, 1 - tp[i].z / 2.6) ** 2.5) if JV == 'B' else TR0 * (1.25 - .55 * (i / (len(tp) - 1)) ** .7)) for i in range(len(tp))]))   # B：幹加粗、近地 1.4 m 內往下張開
    rk = random.Random(SEED + 3)
    for li, (ctrl, r0) in enumerate(LIMBS):
        lp = crspline(ctrl, 6, .2 if JV == 'S' else .28, SEED + li * 11)
        n_ = len(lp); rad = [max(.007 if JV == 'S' else .02, r0 * 1.3 * (1 - (.97 if JV == 'S' else .85) * (i / (n_ - 1)) ** .8)) for i in range(n_)]
        TG['branches'].append((1, lp, rad))
        L_ = sum((lp[i + 1] - lp[i]).length for i in range(n_ - 1))
        nk = int(L_ / (.46 if JX == 'W' else .34 if JV == 'S' else .36))
        for k in range(nk):   # 沿主枝長出二級枝（往外、往上，B 版往下垂）
            t = (.48 if JX == 'F' else .2) + (.52 if JX == 'F' else .8) * (k + rk.uniform(.1, .9)) / nk; i = min(n_ - 2, int(t * (n_ - 1)))
            o = lp[i]; tan = (lp[i + 1] - lp[i]).normalized()
            side = TG['rotated'](TG['perp'](tan), tan, k * 2.39996 + rk.uniform(-.4, .4))
            cd = (tan * .55 + side * .8 + Vector((0, 0, .25 if JV == 'A' else .18 - .25 * t if JV == 'P' else .35 if JV == 'C' else .42 - .25 * t if JV == 'S' else -.15 - .45 * t))).normalized()
            TG['grow'](o, cd, (rk.uniform(.5, .95) if JX == 'F' else rk.uniform(2.3, 3.4) if JX == 'W' else rk.uniform(1.3, 1.8) if JX == 'Y' else rk.uniform(1.5, 2.2) if JV == 'S' else rk.uniform(2.2, 3.3)) * (1.15 - .4 * t), rad[i] * .55, 2, SEED * 7 + li * 100 + k)
# 根：短、粗、很快鑽進土裡（不要尖刺狀長根）
# z1nnz 11/21「樹根要調整一下」：根改成貼著樹幹往下展開的板根，直立扁平、順順地沒入土裡，不再像爪子
_rr = random.Random(SEED + 5)
ROOTS = []
_n = 8 if (KIND == 'J' and JV == 'B') else _rr.choice([5, 6, 7])
for _k in range(_n):
    _a = _k / _n * 6.283 + _rr.uniform(-.35, .35)
    _d = Vector((math.cos(_a), math.sin(_a), 0))
    _sd = Vector((-_d.y, _d.x, 0)) * _rr.uniform(-.25, .25)
    TRr = SPEC['TR']
    _L = _rr.uniform(.8, 1.5) * TRr / .5
    _h = _rr.uniform(.9, 1.4) * TRr / .5
    _pts = [_d * (TRr * .35) + Vector((0, 0, _h)),
            _d * (TRr * .85) + Vector((0, 0, _h * .45)),
            _d * (TRr + _L * .45) + _sd * .5 + Vector((0, 0, .06)),
            _d * (TRr + _L) + _sd + Vector((0, 0, -.25))]
    if KIND == 'J' and JV == 'B':   # 12/07 改良：板根大、貼地爬開、半埋；斜的反方向（-x）是拉力根，最長
        TRr = SPEC['TR'] * 1.6
        _L = _rr.uniform(1.3, 2.0) * (1.0 + .3 * max(0, -_d.x))
        _h = _rr.uniform(.55, .8)
        _pts = [_d * (TRr * .3) + Vector((0, 0, _h)),
                _d * (TRr * .8) + Vector((0, 0, _h * .4)),
                _d * (TRr + _L * .35) + _sd * .6 + Vector((0, 0, .05)),
                _d * (TRr + _L * .7) + _sd * 1.1 + Vector((0, 0, .0)),
                _d * (TRr + _L * .85) + _sd * 1.2 + Vector((0, 0, -.7))]   # 根尾往下鑽進土，不露出尖角
        ROOTS.append((_pts, [TRr * .45, TRr * .36, TRr * .24, TRr * .17, TRr * .12]))
        continue
    ROOTS.append((_pts, [TRr * .42, TRr * .34, TRr * .18, .04]))
# 主幹、主枝、根：用掃描樹皮推進幾何的 tube（有 UV、有凹凸）；細枝留 tree_gen 的網格
big = [b for b in TG['branches'] if b[0] <= 1]
TG['branches'][:] = [b for b in TG['branches'] if b[0] > 1]


LT = 'D:/chengtian/tooling/textures/LeafSet022/LeafSet022_2K-JPG_' if JV in ('P', 'S') and JX != 'F' else 'D:/chengtian/tooling/textures/LeafSet027/LeafSet027_2K-JPG_'


def photo_leaves(old):
    """把 5 頂點葉換成掃描楓葉照片卡：用原本每片葉的位置／方向／顏色，換成 3×3 圖集裡的一格"""
    import bmesh as _bm
    cols = old.color_attributes['LeafColour'].data
    V, F, UV, C = [], [], [], []
    rq = random.Random(SEED + 9)
    for k in range(len(old.vertices) // 5):
        b0 = old.vertices[k * 5].co; tip = old.vertices[k * 5 + 2].co; l = old.vertices[k * 5 + 1].co; r = old.vertices[k * 5 + 3].co
        y = (tip - b0); L = y.length * 1.25 * (1.12 if JX in ('Y', 'W') else 1); y.normalize()
        x = (l - r).normalized(); w = L * (.38 if JX in ('Y', 'W') else .5)
        from mathutils import Matrix as _M
        x = _M.Rotation(rq.uniform(-.7, .7), 3, y) @ x            # 每片繞葉柄轉一點，不要整片同向、側看變一條線
        nn = x.cross(y).normalized()
        base = b0 - y * L * .12; cup = nn * w * rq.uniform(.18, .32)   # 葉中脈拱起
        i = len(V)
        V += [base - x * w, base + cup * .4, base + x * w, base + x * w + y * L, base + y * L + cup * .6, base - x * w + y * L]
        if JV == 'S' and not JX:   # 桑葉：下寬上尖
            w2 = w * 1.12; V[-6:] = [base - x * w2, base + cup * .5, base + x * w2, base + x * w * .5 + y * L * 1.08 - nn * L * .10, base + y * L * 1.08 + cup * .3 - nn * L * .10, base - x * w * .5 + y * L * 1.08 - nn * L * .10]
        F += [(i, i + 1, i + 4, i + 5), (i + 1, i + 2, i + 3, i + 4)]
        # 上層、外層多紅葉；內層多黃綠
        c = cols[k * 5].color
        redness = min(1, max(0, (c[0] - .2) * 1.6 + rq.uniform(-.25, .25)))
        if JX == 'F':
            u0, v0 = 1 / 3 + .015, 1 / 3 + .005
            UV += [(u0, v0), (u0 + .15, v0), (u0 + .30, v0), (u0 + .30, v0 + .32), (u0 + .15, v0 + .32), (u0, v0 + .32)]
        elif JX in ('Y', 'W'):   # 只用四片乾淨的綠葉
            u0, v0 = rq.randrange(1, 3) / 3 + .02, rq.randrange(2) / 2 + .01
            UV += [(u0, v0), (u0 + .145, v0), (u0 + .29, v0), (u0 + .29, v0 + .48), (u0 + .145, v0 + .48), (u0, v0 + .48)]
        elif JV in ('P', 'S'):   # LeafSet022：3 欄 × 2 列的橢圓全緣葉
            ci = (rq.randrange(3), rq.randrange(2)); u0, v0 = ci[0] / 3 + .02, ci[1] / 2 + .01
            UV += [(u0, v0), (u0 + .145, v0), (u0 + .29, v0), (u0 + .29, v0 + .48), (u0 + .145, v0 + .48), (u0, v0 + .48)]
        else:
            cells = [(0, 2), (2, 2), (0, 1), (1, 2), (2, 1), (1, 1), (0, 0), (1, 0), (2, 0)]
            ci = cells[min(8, int(rq.random() * 3 + (1 - redness) * 3))] if rq.random() > .1 else cells[rq.randrange(9)]
            u0, v0 = ci[0] / 3 + .015, ci[1] / 3 + .005
            UV += [(u0, v0), (u0 + .15, v0), (u0 + .30, v0), (u0 + .30, v0 + .32), (u0 + .15, v0 + .32), (u0, v0 + .32)]
        g = .78 + .3 * min(1, (c[0] + c[1]) / 1.1) + rq.uniform(-.08, .08)
        if JX == 'W':   # 上層受光偏亮黃綠、內層深；成團的色差，不要一片均勻
            dp = min(1, max(0, (c[0] - .25) / .45)); cl_ = noise.noise(b0 * .45 + Vector((3.1, 7.7, 1.3))) + rq.uniform(-.2, .2); au = min(1, max(0, (cl_ - (.28, .34, -.05)[WV - 1]) / .4)); g2 = g * (.5 + .42 * dp)
            C += [(g2 * (.58 + (.35, .25, .75)[WV - 1] * au), g2 * (.78 + .12 * au), g2 * (.48 - .22 * au), 1)] * 6
        elif JX:
            dp = min(1, max(0, (c[0] - .25) / .45)); g2 = g * (.5 + .4 * dp) if JX == 'Y' else g * (.55 + .35 * dp)
            yl = rq.random() < (.04 if JX == 'Y' else .07)
            C += [((g2 * 1.5, g2 * 1.05, g2 * .3, 1) if yl else (g2 * .52, g2 * .74, g2 * .5, 1) if JX == 'Y' else (g2 * .50, g2 * .78, g2 * 1.0, 1))] * 6
        elif JV == 'S':   # 桑葉入秋：大多深綠，條子下段先轉黃
            cl_ = noise.noise(b0 * .9 + Vector((3.1, 7.7, 1.3))) + rq.uniform(-.22, .22); au = min(1, max(0, (cl_ - .18) / .3)); dp = min(1, max(0, (c[0] - .25) / .45))
            g2 = g * (.62 + .42 * dp)
            C += [(g2 * (.62 + .62 * au), g2 * (.78 + .12 * au), g2 * (.46 - .18 * au), 1)] * 6
        elif JV == 'P':
            au = rq.random() < .30 + .15 * redness
            C += [((g * 1.5, g * .62, g * .22, 1) if au else (g * .82, g * .9, g * .72, 1))] * 6
        else: C += ([(min(1.6, g * 1.45), g * .42, g * .3, 1)] if os.environ.get('JV') != 'C' else [(min(1.7, g * 1.55), g * (.6 + .3 * rq.random()), g * .2, 1)]) * 6
    if JV == 'P':   # 晚秋：葉子落掉約四成，柿子才露出來
        rk_ = random.Random(SEED + 31); keep = [k for k in range(len(F) // 2) if rk_.random() < .58]
        F = [F[2 * k + j] for k in keep for j in (0, 1)]
    me = bpy.data.meshes.new('MapleLeaves'); me.from_pydata([tuple(v) for v in V], [], F)
    uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', [c for f in F for vi in f for c in UV[vi]])
    att = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); att.data.foreach_set('color', [c for col in C for c in col])
    return me, len(F) // 2


def photo_leaf_mat():
    m = bpy.data.materials.new('MapleLeafPhoto'); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    def img(suf, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(LT + suf + '.jpg'); t.image.colorspace_settings.name = cs; return t
    tc, to, tn, tr_ = img('Color', 'sRGB'), img('Opacity', 'Non-Color'), img('NormalGL', 'Non-Color'), img('Roughness', 'Non-Color')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
    _ci = [i for i in mu.inputs if i.type == 'RGBA']; nt.links.new(tc.outputs['Color'], _ci[0]); nt.links.new(vc.outputs['Color'], _ci[1])
    nt.links.new(next(o for o in mu.outputs if o.type == 'RGBA'), b.inputs['Base Color'])
    nt.links.new(to.outputs['Color'], b.inputs['Alpha'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .8
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY_ADD'; mr.inputs[1].default_value = .4; mr.inputs[2].default_value = .5
    nt.links.new(tr_.outputs['Color'], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = .3
    # 逆光透紅：半透明 BSDF 混 35%，顏色＝葉色提亮
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 1.8; hs.inputs['Saturation'].default_value = 1.2
    nt.links.new(next(o for o in mu.outputs if o.type == 'RGBA'), hs.inputs['Color']); nt.links.new(hs.outputs['Color'], tl.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = .35
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tl.outputs['BSDF'], mx.inputs[2])
    tp = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(to.outputs['Color'], m2.inputs['Fac']); nt.links.new(tp.outputs['BSDF'], m2.inputs[1]); nt.links.new(mx.outputs['Shader'], m2.inputs[2])
    nt.links.new(m2.outputs['Shader'], out.inputs['Surface'])
    return m


def interp(rad, t):
    x = t * (len(rad) - 1)
    i = min(len(rad) - 2, int(x))
    return rad[i] + (rad[i + 1] - rad[i]) * (x - i)


os.environ['GT_NUMIN'] = '16'
for i, (lev, pts, rad) in enumerate(big):
    rf = lambda t, rad=rad: interp(rad, t)
    ex = None
    if lev == 0:
        # 樹幹底部長出 5–7 道板根稜，往下越寬，順順地鋪進土裡（z1nnz 11/21：樹根要調整）
        _ph = [(_a, _rr.uniform(.7, 1.2)) for _a in [k_ / _n * 6.283 + _rr.uniform(-.3, .3) for k_ in range(_n)]]
        _H = 2.1 * SPEC['TR'] / .5
        if JV == 'B' and KIND == 'J':
            _ph = [(_a, _rr.uniform(.8, 1.2) * (1.0 + .35 * max(0, -math.cos(_a)))) for _a in [k_ / 8 * 6.283 + _rr.uniform(-.25, .25) for k_ in range(8)]]
            _H = 2.6

        def ex(ang, z, _ph=_ph, _H=_H):
            u = max(0.0, 1 - (z + .3) / _H)
            if u <= 0:
                return 0.0
            lobe = max(max(0.0, math.cos((ang - a) * 2.6)) ** 2.2 * w for a, w in _ph)
            if JV == 'S': return SPEC['TR'] * (1.35 * lobe * u ** 2.2 + .22 * u ** 2)
            return SPEC['TR'] * (2.4 * lobe * u ** 2.0 + .25 * u ** 2)
    os.environ['GT_NUMIN'] = ('72' if lev == 0 else '40') if JV == 'S' else '56' if lev == 0 else '16'
    objs.append(tube(f'Limb{i}', [tuple(p) for p in pts], radius=rf, flat=lambda t: 1.0, seed=i * 1.7 + SEED,
                     rib=.10 if lev == 0 else .05, twist=.04, extra=ex))
if KIND == 'J' and JV == 'B':   # 12/07：B 版另外長出貼地、半埋的表面根（板根稜接下去往外爬）
    os.environ['GT_NUMIN'] = '20'
    for k_, (pts_, rad_) in enumerate(ROOTS):
        objs.append(tube(f'Root{k_}', [tuple(p) for p in pts_], radius=lambda t, rad_=rad_: interp(rad_, t), flat=lambda t: 1.0 - .35 * t,   # 根尾壓扁貼地（1+.5t 會立成尖角）
                         seed=50 + k_ * 2.3, rib=.08, twist=.03))
wood = TG['tube_mesh']()
uvw = wood.uv_layers.new(name='UV')
_lv = [wood.vertices[l.vertex_index].co for l in wood.loops]
uvw.data.foreach_set('uv', [c for co in _lv for c in ((co.x + co.y) * .9, co.z * .9)])
_mk = wood.color_attributes.new('Mask', 'BYTE_COLOR', 'CORNER')
_mk.data.foreach_set('color', [0, .5, .2, 1] * len(wood.loops))
wo = bpy.data.objects.new('Twigs', wood)
bpy.context.scene.collection.objects.link(wo)
wo.data.materials.append(MAT)
for o in objs:
    if not o.data.materials:
        o.data.materials.append(MAT)
lm, nleaf = TG['leaf_mesh']()
if KIND == 'J':
    lm, nleaf = photo_leaves(lm)
lo = bpy.data.objects.new('Leaves', lm)
bpy.context.scene.collection.objects.link(lo)
lo.data.materials.append(photo_leaf_mat() if KIND == 'J' else TG['leaf_material']())
if KIND == 'J' and JV == 'P':
    # 12/16 柿子：扁圓橘果＋四瓣蒂，掛在樹冠外圍葉群下方（取葉片底部位置往下垂一點）
    import bmesh as _bm
    rf_ = random.Random(SEED + 77); bmf = _bm.new()
    vs = lm.vertices; nl = len(vs) // 6
    cand = [vs[k * 6].co.copy() for k in range(nl)]
    cz = sum(c.z for c in cand) / max(1, len(cand))
    cxy = Vector((sum(c.x for c in cand), sum(c.y for c in cand), 0)) / max(1, len(cand))
    cand.sort(key=lambda c: -((Vector((c.x, c.y, 0)) - cxy).length + .7 * (c.z - cz)))
    outer = cand[:int(len(cand) * .22)]   # 最外圍 22% 的葉位
    rf_.shuffle(outer); NF = 0
    for c in outer[:1500]:
        r_ = rf_.uniform(.042, .052); _o = Vector((c.x - cxy.x, c.y - cxy.y, 0)); _o = _o.normalized() * .10 if _o.length > 0 else _o
        ctr = c + _o - Vector((0, 0, r_ * 1.2 + rf_.uniform(0, .03)))
        res = _bm.ops.create_uvsphere(bmf, u_segments=12, v_segments=8, radius=r_)
        for v in res['verts']:
            v.co.z *= .78; q = v.co.copy(); ang = math.atan2(q.y, q.x)
            v.co.x *= 1 + .05 * math.cos(4 * ang); v.co.y *= 1 + .05 * math.cos(4 * ang)   # 四條淺溝
            v.co += ctr
        for k in range(4):   # 四瓣蒂
            a0 = k * math.pi / 2 + rf_.uniform(-.2, .2); d = Vector((math.cos(a0), math.sin(a0), 0))
            p0 = ctr + Vector((0, 0, r_ * .78)); p1 = p0 + d * r_ * .75 + Vector((0, 0, -.004))
            sd = Vector((-d.y, d.x, 0)) * r_ * .32
            vv = [bmf.verts.new(p0 - sd * .4), bmf.verts.new(p1 - sd), bmf.verts.new(p1 + d * r_ * .2), bmf.verts.new(p1 + sd), bmf.verts.new(p0 + sd * .4)]
            bmf.faces.new(vv)
        NF += 1
    mef = bpy.data.meshes.new('Persimmons'); bmf.to_mesh(mef); bmf.free()
    for pl in mef.polygons: pl.use_smooth = True
    fo = bpy.data.objects.new('Persimmons', mef); bpy.context.scene.collection.objects.link(fo)
    fm = bpy.data.materials.new('PersimmonSkin'); fm.use_nodes = True; fb_ = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    nt_ = fm.node_tree; nz_ = nt_.nodes.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 60
    cr = nt_.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.62, .16, .02, 1); cr.color_ramp.elements[1].color = (.92, .38, .05, 1)
    nt_.links.new(nz_.outputs['Fac'], cr.inputs['Fac']); nt_.links.new(cr.outputs['Color'], fb_.inputs['Base Color'])
    fb_.inputs['Roughness'].default_value = .32; fb_.inputs['Subsurface Weight'].default_value = .15
    fo.data.materials.append(fm)
    print('PERSIMMONS', NF, flush=True)
if JX in ('Y', 'F'):
    rf_ = random.Random(SEED + 77)
    cand = [lm.vertices[k * 6].co.copy() for k in range(len(lm.vertices) // 6)]
    cz = sum(c.z for c in cand) / len(cand); cxy = Vector((sum(c.x for c in cand), sum(c.y for c in cand), 0)) / len(cand)
    def outness(c): return (Vector((c.x, c.y, 0)) - cxy).length + (-.15 if JX == 'Y' else .75) * (c.z - cz)
    cand.sort(key=lambda c: -outness(c)); outer = cand[int(len(cand) * (0 if JX == 'Y' else .03)):int(len(cand) * (.16 if JX == 'Y' else .34))]; rf_.shuffle(outer)
    picked = []
    for c in outer:   # 隔開，不要黏在一起
        if len(picked) >= (64 if JX == 'Y' else 230): break
        if all((c - q).length > (.26 if JX == 'Y' and rf_.random() > .25 else .17) for q in picked): picked.append(c)
    V, F, C = [], [], []
    def grid(rows, cols, loop):   # 把 rows×cols 的點連成面
        i0 = len(V) - rows * cols
        for r in range(rows - 1):
            for k in range(cols if loop else cols - 1): a_, b_ = i0 + r * cols + k, i0 + r * cols + (k + 1) % cols; F.append((a_, b_, b_ + cols, a_ + cols))
    if JX == 'Y':
        for c in picked:
            r_ = rf_.uniform(.068, .090); o_ = Vector((c.x - cxy.x, c.y - cxy.y, 0)); o_ = o_.normalized() * .13 if o_.length else o_
            ctr = c + o_ - Vector((0, 0, r_ * 1.25)); tl_ = Vector((rf_.uniform(-.12, .12), rf_.uniform(-.12, .12), 1)).normalized(); q = Vector((0, 0, 1)).rotation_difference(tl_)
            gr_ = rf_.random(); col = (.34 + .34 * gr_, .40 + .02 * gr_, .025, 1)
            for i in range(11):   # 梨形：上窄下圓
                t = i / 10 * math.pi; z_ = math.cos(t); w_ = math.sin(t) * (1 - .24 * max(0, z_)); h_ = z_ * (1.16 if z_ > 0 else .92)
                for k in range(16):
                    a_ = k / 16 * math.tau; V.append(ctr + q @ Vector((math.cos(a_) * w_, math.sin(a_) * w_, h_)) * r_); C.append(col)
            grid(11, 16, True)
            top = ctr + q @ Vector((0, 0, r_ * 1.14))   # 果梗接回枝條
            for p_, w_ in ((top, .006), (top.lerp(c, .5), .005), (c + Vector((0, 0, .05)), .005)):
                for k in range(5): a_ = k / 5 * math.tau; V.append(p_ + Vector((math.cos(a_), math.sin(a_), 0)) * w_); C.append((.10, .13, .04, 1))
            grid(3, 5, True)
    else:
        for c in picked:
            ax = Vector((c.x - cxy.x, c.y - cxy.y, .9 * (c.z - cz) + .5)).normalized(); ax = (ax + Vector((rf_.uniform(-.3, .3), rf_.uniform(-.3, .3), rf_.uniform(-.1, .3)))).normalized()
            q = Vector((0, 0, 1)).rotation_difference(ax); ctr = c + ax * .095; bud = rf_.random() < .22; deep = rf_.random()   # 早白午粉晚深紅，同一棵有深有淺
            L_ = rf_.uniform(.066, .086) * (.55 if bud else 1); c0 = Vector((.90, .42, .54)).lerp(Vector((.74, .08, .22)), deep ** 1.2)
            for wi, (np_, ln, op) in enumerate(((6, 1., 1.32), (6, .84, 1.0), (6, .64, .66), (5, .44, .34)) if not bud else ((5, 1., .22), (4, .85, .1))):
                for k in range(np_):
                    a0 = (k + .5 * (wi % 2) + rf_.uniform(-.12, .12)) / np_ * math.tau; op_ = op + rf_.uniform(-.12, .12); ph = rf_.uniform(0, 6)
                    rd = Vector((math.cos(a0), math.sin(a0), 0)); sd = Vector((-rd.y, rd.x, 0))
                    for i in range(5):
                        t = i / 4; an_ = op_ * (.45 + .6 * t); d_ = rd * math.sin(an_) + Vector((0, 0, math.cos(an_))); up_ = Vector((0, 0, math.sin(an_))) - rd * math.cos(an_)
                        hw = L_ * ln * .52 * (math.sin(min(1, t * 1.12 + .12) * math.pi * .62) ** .8) * (1 - .35 * max(0, t - .8) / .2)
                        for j in range(5):
                            u = j / 4 * 2 - 1; ruf = L_ * (.07 * t * t * math.sin(u * 5 + ph) + .10 * u * u * t)
                            V.append(ctr + q @ (d_ * L_ * ln * t * (1 - .10 * u * u * t) + sd * u * hw + up_ * ruf)); cc = c0 * (1.05 - .30 * (1 - t) - .10 * (wi == 3)); C.append((cc.x, cc.y * (.75 + .35 * t), cc.z * (.8 + .25 * t), 1))
                    grid(5, 5, False)
            for p_, w_ in ((ctr - ax * .10 * L_, .005), (ctr.lerp(c, .6) - ax * .02, .0035), (c - ax * .04, .003)):   # 花梗接回枝葉
                for k in range(5): a0 = k / 5 * math.tau; V.append(p_ + q @ Vector((math.cos(a0), math.sin(a0), 0)) * w_); C.append((.18, .26, .08, 1))
            grid(3, 5, True)
            for k in range(5):   # 萼片
                a0 = k / 5 * math.tau; rd = Vector((math.cos(a0), math.sin(a0), 0)); sd = Vector((-rd.y, rd.x, 0))
                for t, w_, o_, z_ in ((0, .004, 0, -.10), (.5, .011, .40, -.02), (1, .001, .55 if not bud else .42, .38)):
                    for u in (-1, 0, 1): V.append(ctr + q @ (rd * o_ * L_ + sd * u * w_ + Vector((0, 0, z_ * L_)))); C.append((.16, .24, .08, 1))
                grid(3, 3, False)
    mef = bpy.data.meshes.new('JXFruit'); mef.from_pydata([tuple(v) for v in V], [], F)
    for pl in mef.polygons: pl.use_smooth = True
    at_ = mef.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); at_.data.foreach_set('color', [x for c in C for x in c])
    fo = bpy.data.objects.new('Pomelos' if JX == 'Y' else 'FurongFlowers', mef); bpy.context.scene.collection.objects.link(fo)
    fm = bpy.data.materials.new('PomeloSkin' if JX == 'Y' else 'FurongPetal'); fm.use_nodes = True; nt_ = fm.node_tree; fb_ = next(n for n in nt_.nodes if n.type == 'BSDF_PRINCIPLED')
    vc_ = nt_.nodes.new('ShaderNodeVertexColor'); vc_.layer_name = 'Tint'; nt_.links.new(vc_.outputs['Color'], fb_.inputs['Base Color'])
    if JX == 'Y':   # 柚皮油胞：細小凹點
        vo_ = nt_.nodes.new('ShaderNodeTexVoronoi'); vo_.inputs['Scale'].default_value = 260; bu_ = nt_.nodes.new('ShaderNodeBump'); bu_.inputs['Strength'].default_value = .25; bu_.inputs['Distance'].default_value = .002
        tc_ = nt_.nodes.new('ShaderNodeTexCoord'); nt_.links.new(tc_.outputs['Object'], vo_.inputs['Vector']); nt_.links.new(vo_.outputs['Distance'], bu_.inputs['Height']); nt_.links.new(bu_.outputs['Normal'], fb_.inputs['Normal'])
        fb_.inputs['Roughness'].default_value = .42; fb_.inputs['Subsurface Weight'].default_value = .08; fb_.inputs['Subsurface Scale'].default_value = .02
    else: fb_.inputs['Roughness'].default_value = .7; fb_.inputs['Subsurface Weight'].default_value = .35; fb_.inputs['Subsurface Scale'].default_value = .01
    fo.data.materials.append(fm); print('JX', JX, len(picked), 'TRIS', sum(len(p.vertices) - 2 for p in mef.polygons), flush=True)
zs = [v.co.z for v in lm.vertices]
print('KIND', KIND, 'LEAVES', nleaf, 'HEIGHT', round(max(zs), 1), 'TRIS', sum(len(p.vertices) - 2 for o in (wo, lo) for p in o.data.polygons))

if 'save' in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=f'D:/chengtian/4-素材與快取/bark-sample/broadleaf_{KIND}_{TAG}.blend')
if 'norender' in ARGS:
    raise SystemExit
tail = tail[:tail.index('# 1.75 m 人形尺')]
tail = tail.replace("primitive_grid_add(x_subdivisions=400, y_subdivisions=400, size=130)", "primitive_grid_add(x_subdivisions=200, y_subdivisions=200, size=100)")
tail = tail.replace("vol.inputs['Density'].default_value = .0055", "vol.inputs['Density'].default_value = .003")
exec(compile(tail, BASE, 'exec'))
if JV == 'S':   # 用村子的白天光看，灰陰天看不出好壞
    bg.inputs[0].default_value = (.46, .62, .86, 1); bg.inputs[1].default_value = 1.0; s.data.energy = 5.0; s.data.angle = math.radians(2); vol.inputs['Density'].default_value = 0
    gr.color_ramp.elements[0].color = (.07, .09, .03, 1); gr.color_ramp.elements[1].color = (.16, .17, .07, 1)
hm = bpy.data.materials.new('Human')
hm.use_nodes = True
next(n for n in hm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.75, .72, .66, 1)
bpy.ops.mesh.primitive_cylinder_add(radius=.22, depth=1.75, location=(3.5, -2.5, .875))
bpy.context.object.data.materials.append(hm)


def shot(n, loc, tgt, lens, res=(1200, 1200)):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.data.lens = lens
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = OUT + f'bl{KIND}_{TAG}_{n}.png'
    bpy.ops.render.render(write_still=True)


s = TH / 16 * (1.2 if JV == 'S' else 1)
XO = 4.0 if KIND == 'J' and JV == 'B' else 0   # B 版樹冠偏右，鏡頭跟著移
shot('full', (XO, -40 * s, 5 * s), (XO, 0, 8 * s if JV != 'S' else 3.1 if JX not in ('F', 'W') else 1.7 if JX == 'F' else 6), 42 if JX != 'F' else 60)
shot('crown', (14 * s + XO, -16 * s, 6 * s), (XO, 0, 10 * s if JV != 'S' else 3.4 if JX not in ('F', 'W') else 1.8 if JX == 'F' else 6.5), 30 if JX != 'F' else 45)
if JX == 'W': shot('near', (3.5, -8.5, 1.65), (-.6, 0, 3.6), 26)
elif JX: shot('fruit', (3.6, -5.4, 2.4) if JX == 'Y' else (1.6, -4.2, 2.3), (.5, -.8, 2.5) if JX == 'Y' else (.2, -.3, 1.9), 45)
shot('base', (3.2 * s, -5.0 * s, 1.3) if JV != 'S' else (2.2, -4.2, 1.6), (0, 0, .9) if JV != 'S' else (0, 0, 1.5), 28, (1200, 900))
if KIND == 'J' and JV == 'P':
    shot('fruit', (4.6, -5.2, 3.0), (2.2, -1.6, 3.6), 40)
if KIND == 'J':
    lo.hide_render = True
    shot('bare', (XO, -40 * s, 5 * s), (XO, 0, 8 * s if JV != 'S' else 3.1 if JX not in ('F', 'W') else 1.7 if JX == 'F' else 6), 42 if JX != 'F' else 60)
