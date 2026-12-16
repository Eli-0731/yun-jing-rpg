# 青溪村民居產生器（12/01）：每個位置一組設定（看 house_refs/ 裡那棟房子在設計圖的樣子決定），共用 h18 的瓦片、灰泥、木料、窗
#   blender -b --factory-startup -P qx_house_gen.py -- slot=H03 [quick] [save] [render]
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
SLOT = next((a[5:] for a in argv if a.startswith('slot=')), 'H03')
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
_CX = json.load(open('D:/chengtian/1-進行中/codex-a1-houses/match_work/qx_house_configs.json', encoding='utf-8'))
CFG = _CX[SLOT] if SLOT in _CX else json.load(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_configs.json', encoding='utf-8'))[SLOT]      # 12/06 Codex 沒調過的房子用核心的設定
_CORE = json.load(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_configs.json', encoding='utf-8'))
if _CORE.get(SLOT, {}).get('core_redo'):   # 12/07 核心重做過的房子（Josh 16 棟）以核心設定為準，蓋過 Codex 的
    CFG = _CORE[SLOT]
OUT = 'D:/chengtian/4-素材與快取/a1-scene/gen/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
seed = int(SLOT[1:]) * 7 + 3
R = random.Random(seed)
exec(open(A1 + 'qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=seed)
TILE_PITCH, TILE_R = CFG.get('tile', [.36, .1])
P = SLOT + '_'

W, D = CFG['W'], CFG['D']
ST = CFG.get('storeys', 1)
PL = CFG.get('plinth', .5)
F1 = 3.0
EAVE = CFG.get('eave', 3.0 if ST == 1 else 5.7)
PITCH = math.radians(CFG.get('pitch', 27))
ROOF = CFG.get('roof', 'long')          # long：屋脊平行正面；gable：山牆朝正面
OV = CFG.get('overhang', 1.0)
half = (D / 2) if ROOF == 'long' else (W / 2)
TAN = math.tan(PITCH)
RIDGE = EAVE + half * TAN

# ---- 石基、牆 ----
stone_course(-W / 2 - .05, W / 2 + .05, -D / 2 - .05, D / 2 + .05, 0, PL, P + 'Plinth')
if ROOF == 'long':
    gab = [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (0, RIDGE - .02), (-D / 2, EAVE)]
    wall_slab(P + 'GableL', gab, -W / 2, 'x'); wall_slab(P + 'GableR', gab, W / 2 - .22, 'x')
    wall_slab(P + 'Front', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], -D / 2, 'y')
    wall_slab(P + 'Back', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], D / 2 - .22, 'y')
    SLM = math.hypot(D / 2 + OV, (D / 2 + OV) * TAN)
    for sgn in (-1, 1):
        tile_roof_plane((0, 0, RIDGE + .06), W + 1.0, SLM, (0, sgn, 0), math.degrees(PITCH), P + f'Roof{sgn}', sag=.1)
    ridge((-W / 2 - .5, 0, RIDGE), (W / 2 + .5, 0, RIDGE), RIDGE, P + 'Ridge')
    for xx in (-W / 2 - .47, W / 2 + .47):
        for sgn in (-1, 1):
            barge((xx, 0, RIDGE + .02), (xx, sgn * (D / 2 + OV), RIDGE - (D / 2 + OV) * TAN + .02))
    for k in range(max(4, int(W / .9))):   # 簷下樑頭
        x = -W / 2 + W * (k + .5) / max(4, int(W / .9))
        box(P + 'BeamEnd', (x, -D / 2 - .34, EAVE - .55), (.13, .72, .15), M_WD2)
else:
    gab = [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (0, RIDGE - .02), (-W / 2, EAVE)]
    wall_slab(P + 'Front', gab, -D / 2, 'y'); wall_slab(P + 'Back', gab, D / 2 - .22, 'y')
    wall_slab(P + 'L', [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (-D / 2, EAVE)], -W / 2, 'x')
    wall_slab(P + 'R', [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (-D / 2, EAVE)], W / 2 - .22, 'x')
    SLM = math.hypot(W / 2 + .55, (W / 2 + .55) * TAN)
    for sgn in (-1, 1):
        tile_roof_plane((0, 0, RIDGE + .06), D + 2 * OV, SLM, (sgn, 0, 0), math.degrees(PITCH), P + f'Roof{sgn}', sag=.08)
    ridge((0, -D / 2 - OV, RIDGE), (0, D / 2 + OV, RIDGE), RIDGE, P + 'Ridge')
    for yy in (-D / 2 - OV + .03, D / 2 + OV - .03):
        for sgn in (-1, 1):
            barge((0, yy, RIDGE + .02), (sgn * (W / 2 + .55), yy, RIDGE - (W / 2 + .55) * TAN + .02))
    for k in range(4):   # 山牆下樑頭
        x = -W / 2 + W * (k + .5) / 4
        zz = EAVE + (RIDGE - EAVE) * (1 - abs(x) / (W / 2)) - .3
        cyl(P + 'Purlin', (x, -D / 2 + .1, zz), (x, -D / 2 - .35, zz), .075, M_WD, 8)
# ---- 12/01 屋頂細部（使用者：屋頂太薄、跟牆的接合比例不對）----
#   簷口：牆頂木樑（挑簷檁）＋一排圓椽伸出＋封簷板＋瓦當滴水收邊；山牆：封邊筒瓦一路滾下來＋厚博風板；屋脊：加高成疊瓦脊
def roof_detail(L_, half, ov, verge_x, rot90):
    n0 = len(ALL)
    ze = RIDGE + .06 - (half + ov) * TAN          # 簷口瓦面高度
    for sg in (-1, 1):
        yw = sg * half; ye = sg * (half + ov)
        cyl(P + 'WallPlate', (-L_ / 2 + .3, yw + sg * .06, EAVE - .1), (L_ / 2 - .3, yw + sg * .06, EAVE - .1), .11, M_WD2, 10)   # 牆頂挑簷檁
        nr = int((L_ - .6) / .36)
        for k in range(nr + 1):   # 圓椽：從牆裡斜出到簷口
            x = -L_ / 2 + .3 + k * (L_ - .6) / nr
            z0 = EAVE + .05; z1 = ze - .16
            cyl(P + 'Rafter', (x, yw + sg * .02, EAVE - .02), (x, ye - sg * .06, z1), .045, M_WD2, 8)
        # 望板（簷下看得到的木板底）
        bm_ = bmesh.new()
        vs_ = [bm_.verts.new(v) for v in ((-L_ / 2, yw, EAVE + .02), (L_ / 2, yw, EAVE + .02), (L_ / 2, ye - sg * .05, ze - .1), (-L_ / 2, ye - sg * .05, ze - .1))]
        bm_.faces.new(vs_ if sg < 0 else vs_[::-1]); from_bm(bm_, P + 'Soffit', M_WD)
        # 封簷板
        box(P + 'Fascia', (0, ye - sg * .04, ze - .13), (L_ + .1, .07, .2), M_WD2)
        # 瓦當＋滴水：每一溝一片
        nc = int(L_ / TILE_PITCH)
        for k in range(nc):
            x = -L_ / 2 + (k + .5) * L_ / nc
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=TILE_R * .95, depth=.035, location=(x, ye + sg * .015, ze + .02), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_TL)
            xd = x + L_ / nc / 2
            bm_ = bmesh.new()
            vv_ = [bm_.verts.new(v) for v in ((xd - .1, ye + sg * .01, ze - .02), (xd + .1, ye + sg * .01, ze - .02), (xd, ye + sg * .03, ze - .13))]
            bm_.faces.new(vv_); o_ = from_bm(bm_, P + 'Drip', M_TL); o_.modifiers.new('s', 'SOLIDIFY').thickness = .025
    # 山牆封邊：一路筒瓦＋厚博風板
    for vx in (-verge_x, verge_x):
        for sg in (-1, 1):
            a_ = Vector((vx, 0, RIDGE + .2)); b_ = Vector((vx, sg * (half + ov), ze + .06))
            n_ = int((b_ - a_).length / .3)
            for k in range(n_):
                p0 = a_.lerp(b_, k / n_); p1 = a_.lerp(b_, (k + 1) / n_)
                cyl(P + 'VergeTile', p0, p1 + (p1 - p0) * .08, TILE_R * 1.15, M_TL, 10)
            mid = (a_ + b_) / 2 - Vector((0, 0, .26)); d_ = b_ - a_
            box(P + 'BargeBig', mid + Vector((math.copysign(.03, vx), 0, 0)), (.09, d_.length + .2, .34), M_WD2, (math.atan2(d_.z, d_.y) * (1 if sg > 0 else 1) - (0 if sg > 0 else math.pi), 0, 0))
    # 屋脊加高：瓦條疊三層＋脊頂筒瓦
    for k, (hz, wd) in enumerate(((.16, .42), (.3, .34), (.42, .28))):
        box(P + 'RidgeStack', (0, 0, RIDGE + hz), (2 * verge_x + .2 - k * .1, wd, .14), M_TL, bev=.02)
    cyl(P + 'RidgeCap', (-verge_x - .05, 0, RIDGE + .53), (verge_x + .05, 0, RIDGE + .53), .1, M_TL, 12)
    if rot90:
        for o in ALL[n0:]:
            o.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'Z') @ o.matrix_world


if ROOF == 'long':
    roof_detail(W + 1.0, D / 2, OV, W / 2 + .45, False)
else:
    roof_detail(D + 2 * OV, W / 2, .55, D / 2 + OV - .05, True)

if CFG.get('chimney'):
    cx = CFG['chimney'] * W / 2
    box(P + 'Chimney', (cx, D / 4, RIDGE - .7), (.6, .6, 2.0), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .45)
    box(P + 'ChimCap', (cx, D / 4, RIDGE + .32), (.8, .8, .1), M_ST); set_attr(ALL[-1], 'tv', lambda co: .3)

# ---- 二樓木構架露明 ----
if ST == 2 and CFG.get('upper_frame'):
    for z, h in ((F1, .2), (EAVE - .12, .18)):
        box(P + 'FrameBeam', (0, -D / 2 - .05, z), (W + .05, .12, h), M_WD2)
    n = int(W / 1.3)
    for k in range(n + 1):
        box(P + 'FramePost', (-W / 2 + .06 + k * (W - .12) / n, -D / 2 - .05, (F1 + EAVE) / 2), (.13, .1, EAVE - F1), M_WD2)
elif ST == 2:
    box(P + 'FloorBeam', (0, -D / 2 - .06, F1 + .1), (W + .1, .14, .16), M_WD2)

# ---- 窗：[x 比例, 樓層, 寬, 高, 有沒有小瓦簷] ----
for (fx, fl, ww, hh, eave) in CFG.get('windows', []):
    zc = (PL + 1.35) if fl == 1 else (F1 + 1.15)
    lattice_window((fx * W / 2, -D / 2 - .02, zc), ww, hh, (0, -1, 0), P + 'Win', eave=bool(eave))
for (side, fy, fl) in CFG.get('side_windows', []):
    zc = (PL + 1.4) if fl == 1 else (F1 + 1.2)
    lattice_window((side * (W / 2 + .02), fy * D / 2, zc), .6, .6, (side, 0, 0), P + 'WinS', eave=False)
if not CFG.get('back'):
    lattice_window((W * .15, D / 2 + .02, PL + 1.4), .7, .6, (0, 1, 0), P + 'WinB', eave=False)

# ---- 門 ----
dx = CFG.get('door', [0, 'single'])[0] * W / 2
kind = CFG.get('door', [0, 'single'])[1]
dw = 1.5 if kind == 'double' else .95
if kind == 'double':
    for s_ in (-1, 1):
        box(P + 'DoorLeaf', (dx + s_ * dw / 4, -D / 2 - .03, PL + 1.05), (dw / 2 - .02, .08, 2.1), M_WD2)
else:
    box(P + 'Door', (dx, -D / 2 - .03, PL + 1.0), (dw, .08, 2.0), M_WD2)
for s_ in (-1, 1):
    box(P + 'DoorJamb', (dx + s_ * (dw / 2 + .08), -D / 2 - .07, PL + 1.1), (.15, .14, 2.25), M_WD)
box(P + 'DoorHead', (dx, -D / 2 - .07, PL + 2.25), (dw + .4, .16, .17), M_WD)
for k in range(3 if PL > .45 else 2):
    box(P + 'Step', (dx, -D / 2 - .3 - (2 - k) * .3, (k + 1) * PL / 3 - PL / 6), (dw + .8 - k * .15, .32, PL / 3 * (k + 1)), M_ST, bev=.03)
    set_attr(ALL[-1], 'tv', lambda co: .55)
if CFG.get('door_eave'):
    tile_roof_plane((dx, -D / 2 - .03, min(PL + 2.95, EAVE - .45)), dw + 1.4, 1.05, (0, -1, 0), 22, P + 'DoorEave', sag=.02)
    for s_ in (-1, 1):
        cyl(P + 'DoorBrace', (dx + s_ * (dw / 2 + .35), -D / 2 - .02, PL + 2.0), (dx + s_ * (dw / 2 + .35), -D / 2 - .8, PL + 2.6), .045, M_WD2, 6)
    if CFG.get('lanterns'):
        for s_ in (-1, 1):
            lathe(P + 'Lantern', [(.0, -.34), (.11, -.3), (.16, -.17), (.11, -.02), (.0, 0)], (dx + s_ * (dw / 2 + .2), -D / 2 - .55, PL + 2.45), M_STRAW, 14)

# ---- 店面：[x0 比例, x1 比例] 一整段開敞（暗的店內＋拆下的門板＋貨架和陶罐）----
if CFG.get('shop'):
    s0, s1 = CFG['shop'][0] * W / 2, CFG['shop'][1] * W / 2
    M_DARK = mat_simple(P + 'Dark', [(.3, (.02, .015, .01)), (.7, (.05, .035, .02))], 3, .9, 0)
    box(P + 'ShopHole', ((s0 + s1) / 2, -D / 2 - .01, PL + 1.1), (s1 - s0, .04, 2.1), M_DARK)
    for s_ in (s0, s1):
        box(P + 'ShopPost', (s_, -D / 2 - .08, PL + 1.15), (.16, .16, 2.3), M_WD)
    box(P + 'ShopLintel', ((s0 + s1) / 2, -D / 2 - .08, PL + 2.25), (s1 - s0 + .2, .18, .2), M_WD)
    for k in range(3):   # 拆下的門板靠在一邊
        box(P + 'Shutter', (s1 + .25 + k * .05, -D / 2 - .25 - k * .04, PL + 1.0), (.3, .04, 1.9), M_WD2, (math.radians(-6 - k * 2), 0, 0))
    box(P + 'Counter', ((s0 + s1) / 2, -D / 2 - .45, PL + .45), (s1 - s0 - .2, .55, .9), M_WD)
    for k in range(int((s1 - s0) / .36)):   # 檯面上陶罐、竹簍（有空位、高矮不一）
        x = s0 + .3 + k * .36 + R.uniform(-.06, .06)
        if R.random() < .3:
            continue
        if R.random() < .55:
            lathe(P + 'Pot', [(.05, 0), (.11, .08), (.12, .2), (.07, .28), (.06, .31)], (x, -D / 2 - .45, PL + .9), M_POT, 12)
        else:
            lathe(P + 'Bskt', [(.08, 0), (.12, .03), (.14, .16), (.15, .17)], (x, -D / 2 - .45, PL + .9), M_STRAW, 12)
    for k in range(max(2, int((s1 - s0) / 1.1))):   # 地上大甕：三三兩兩成堆、大小不一、不排成一列
        cx_ = s0 + .3 + R.uniform(0, s1 - s0 - .6); cy_ = -D / 2 - R.uniform(.95, 1.4)
        for q in range(R.randint(1, 3)):
            sc_ = R.uniform(.6, 1.15)
            lathe(P + 'Jar', [(.12 * sc_, 0), (.24 * sc_, .12 * sc_), (.27 * sc_, .35 * sc_), (.2 * sc_, .55 * sc_), (.13 * sc_, .6 * sc_), (.14 * sc_, .66 * sc_)],
                  (cx_ + R.uniform(-.35, .35), cy_ + R.uniform(-.25, .25), 0), M_POT)

# ---- 前披簷（二樓房子一樓上方，或一層房子的門廊）＋柱子 ----
if CFG.get('front_eave'):
    fz = (F1 + .25) if ST == 2 else (EAVE - .1)
    tile_roof_plane((0, -D / 2 - .02, fz + .5 + CFG.get('fe_depth', 1.6) * .25 - .4), W - .2 + CFG.get('fe_wide', 0), CFG.get('fe_depth', 1.6), (0, -1, 0), CFG.get('fe_pitch', 22), P + 'FrontEave', sag=.03)
    if CFG.get('porch_posts'):
        for k in range(CFG['porch_posts']):
            x = -W / 2 + .3 + k * (W - .6) / (CFG['porch_posts'] - 1)
            cyl(P + 'PorchPost', (x, -D / 2 - 1.35, 0), (x, -D / 2 - 1.35, fz - .1), .085, M_WD, 10)
        cyl(P + 'PorchBeam', (-W / 2 + .1, -D / 2 - 1.35, fz - .1), (W / 2 - .1, -D / 2 - 1.35, fz - .1), .09, M_WD, 10)

# ---- 掛物：[種類, x 比例] ----
hz = (F1 + .05) if ST == 2 else (EAVE - .55)
for (kind_, fx) in CFG.get('hang', []):
    x = fx * W / 2
    top = Vector((x, -D / 2 - .25, hz))
    cyl(P + 'HangPeg', (x, -D / 2 - .02, hz + .06), (x, -D / 2 - .3, hz + .06), .02, M_WD, 6)
    if kind_ == 'chili':
        for q in range(44):
            a = q * 2.39; p = top + Vector((0, 0, -.06 - q * .026))
            dvec = Vector((math.cos(a), math.sin(a) * .7, -.85)).normalized()
            cyl(P + 'Chili', p, p + dvec * .17, .03, M_CHILI, 6, .005)
    elif kind_ == 'corn':
        for q in range(R.randint(7, 10)):
            a = q * .8 + R.uniform(-.2, .2); rr = .04 + .035 * (q % 2)
            p0 = top + Vector((math.cos(a) * .03, math.sin(a) * .03, -.06 - .07 * (q % 3)))
            p1 = p0 + Vector((math.cos(a) * rr, math.sin(a) * rr, -.18))
            cyl(P + 'Husk', p0, p1, .014, M_STRAW, 5, .035)
            cyl(P + 'Corn', p1, p1 + Vector((math.cos(a) * .02, math.sin(a) * .02, -.34)), .058, M_CORN, 10, .03)
    elif kind_ == 'herb':
        for q in range(16):
            a = q * 2.4; rr = .03 + .06 * (q % 4) / 3
            cyl(P + 'Herb', top, top + Vector((math.cos(a) * rr * 1.6, math.sin(a) * rr, -R.uniform(.45, .65))), .014, M_LEAF, 4, .045)
    elif kind_ == 'sieve':
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=.3, depth=.035, location=(x, -D / 2 - .06, hz - .25), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_STRAW)

# ---- 側邊柴棚 ----
if CFG.get('woodshed'):
    side = CFG['woodshed']
    SX0 = side * (W / 2 + .05); SX1 = side * (W / 2 + 1.4)
    for y in (-D / 2 + .3, -D / 2 + 2.5):
        cyl(P + 'ShedPost', (SX1, y, 0), (SX1, y, 2.0), .06, M_WD, 8)
    tile_roof_plane((SX0, -D / 2 + 1.4, 2.5), 2.8, 1.65, (side, 0, 0), 20, P + 'ShedRoof', sag=.02)
    for r_ in range(11):
        for c_ in range(7):
            x = SX0 + side * (.12 + c_ * .17 + (.08 if r_ % 2 else 0))
            if abs(x) > abs(SX1) - .08:
                continue
            cyl(P + 'Log', (x, -D / 2 + .2, .09 + r_ * .15), (x, -D / 2 + 1.1, .09 + r_ * .15), .075 + R.uniform(-.012, .012), M_LOG, 8)

# ---- 門口生活物件、爬藤 ----
def do_prop(fx, kind_, near=None):
    x = fx * W / 2; y = -D / 2 - (near if near is not None else R.uniform(.45, .8))
    if kind_ == 'jar':
        lathe(P + 'Jar', [(.13, 0), (.26, .12), (.3, .36), (.22, .6), (.15, .66), (.16, .72)], (x, y, 0), M_POT)
    elif kind_ == 'basket':
        lathe(P + 'Basket', [(.16, 0), (.22, .05), (.26, .36), (.27, .4)], (x, y, 0), M_STRAW, 18)
    elif kind_ == 'pot':
        lathe(P + 'FlowerPot', [(.1, 0), (.15, .2), (.16, .23)], (x, y, 0), M_POT, 14)
        for q in range(9):
            a = q * 2.4
            cyl(P + 'PotLeaf', (x, y, .2), (x + math.cos(a) * .2, y + math.sin(a) * .2, .5 + R.uniform(0, .15)), .02, M_LEAF, 4, .05)
    elif kind_ == 'sieve':
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=.42, depth=.04, location=(x, -D / 2 - (near if near is not None else .3), .45), rotation=(math.radians(80), 0, 0)); link(bpy.context.object, M_STRAW)
    elif kind_ == 'bench':
        box(P + 'Bench', (x, y, .4), (1.0, .3, .05), M_WD)
        for dx_ in (-.4, .4):
            box(P + 'BLeg', (x + dx_, y, .2), (.05, .26, .4), M_WD)
for (fx, kind_) in CFG.get('props', []):
    do_prop(fx, kind_)
for (fx, n) in CFG.get('vines', []):
    vine((fx * W / 2, -D / 2 - .02, PL), n, 2.2 if ST == 1 else 3.6, .55, seed + int(fx * 10))


# ==== 12/01 照設計圖逐棟對齊用的加項 ====
M_WDARK = mat_simple(P + 'WinDark', [(.3, (.015, .012, .01)), (.7, (.04, .03, .02))], 3, .9, 0)


def back(fn, *a, **k):
    """在正面做好再轉 180 度到背面（背面＝本地 +Y）"""
    n = len(ALL); before = set(bpy.data.objects); fn(*a, **k)
    for o in set(ALL[n:]) | (set(bpy.data.objects) - before):   # 12/07：lathe 做的甕不進 ALL，之前會留在正面
        o.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ o.matrix_world


def side(fn, sign, *a, **k):
    """把正面物件旋轉到左右山牆；sign=1 是本地 +X。"""
    n = len(ALL); fn(*a, **k)
    move = Matrix.Translation((sign * (W - D) / 2, 0, 0))
    turn = Matrix.Rotation(sign * math.pi / 2, 4, 'Z')
    for o in ALL[n:]:
        o.matrix_world = move @ turn @ o.matrix_world


def win(fx, fl, ww, hh, eave=0, dark=0, zc=None):
    n = len(ALL)
    zc = zc if zc is not None else ((PL + 1.35) if fl == 1 else (F1 + 1.15))
    lattice_window((fx * W / 2, -D / 2 - .02, zc), ww, hh, (0, -1, 0), P + 'Win', eave=bool(eave))
    if dark:
        for o in ALL[n:]:
            if o.name.startswith(P + 'Win_glow'):
                o.data.materials[0] = M_WDARK


def hang_rod(x0, x1, z, items):
    HS = CFG.get('hang_scale', 1.0)
    """牆上橫掛一根竹竿（兩頭木栓），竿上掛長串辣椒、玉米、草藥"""
    x0 *= W / 2; x1 *= W / 2
    cyl(P + 'Rod', (x0, -D / 2 - .2, z), (x1, -D / 2 - .2, z), .05, M_STRAW, 12)
    for xx in (x0 + .15, x1 - .15):
        cyl(P + 'RodPeg', (xx, -D / 2 - .01, z - .02), (xx, -D / 2 - .24, z - .02), .025, M_WD2, 6)
    for (kind_, f) in items:
        x = x0 + (x1 - x0) * f; top = Vector((x, -D / 2 - .2, z - .03))
        cyl(P + 'Tie', top, top + Vector((0, 0, -.12)), .008, M_STRAW, 4)
        top = top + Vector((0, 0, -.12))
        if kind_ == 'chili':   # 長串：一條芯，辣椒四面朝外下垂
            L_ = CFG.get('chili_len', .85) * R.uniform(.9, 1.1); nq = int(L_ / .011)
            for q in range(nq):
                a = q * 2.39; p = top + Vector((0, 0, -q * .011))
                r_ = .13 * HS * (1 - (q / nq) ** 2 * .7)
                dvec = Vector((math.cos(a), math.sin(a) * .8, -.7)).normalized()
                cyl(P + 'Chili', p + Vector((math.cos(a), math.sin(a), 0)) * r_ * .3, p + dvec * (.16 + R.uniform(0, .06)) * HS, .026 * HS, M_CHILI, 6, .004)
        elif kind_ == 'corn':
            p0 = top
            for q in range(R.randint(2, 3)):
                a = R.uniform(-.4, .4)
                p1 = p0 + Vector((math.sin(a) * .03, 0, -.05))
                for hk in range(4):   # 外皮往上翻開
                    ha = hk * 1.57 + R.uniform(-.3, .3)
                    cyl(P + 'Husk', p1 + Vector((0, 0, -.12 * HS)), p1 + Vector((math.cos(ha) * .1, math.sin(ha) * .06, .12)) * 1 + Vector((0, 0, 0)), .03 * HS, M_STRAW, 5, .006)
                cyl(P + 'Corn', p1 + Vector((0, 0, -.1 * HS)), p1 + Vector((math.sin(a) * .05, -.02, -.5 * HS)), .05 * HS, M_CORN, 12, .035 * HS)
        elif kind_ == 'herb':
            for q in range(16):
                a = q * 2.4; rr = .03 + .06 * (q % 4) / 3
                cyl(P + 'Herb', top, top + Vector((math.cos(a) * rr * 1.6, math.sin(a) * rr, -R.uniform(.45, .65))), .014, M_LEAF, 4, .045)


M_FLW = {'pink': mat_simple('QX_FlowerPink', [(.3, (.55, .22, .4)), (.7, (.8, .45, .62))], 20, .6, .1), 'purple': mat_simple('QX_FlowerPurple', [(.3, (.3, .14, .45)), (.7, (.5, .3, .68))], 20, .6, .1), 'yellow': mat_simple('QX_FlowerYellow', [(.3, (.6, .45, .05)), (.7, (.85, .7, .15))], 20, .6, .1)}   # 12/07 H11 黃花


def big_vine(start, n_branch, height, spread, sd, leaf=(.09, .17), flowers=None):
    rv = random.Random(sd)
    bm = bmesh.new(); lbm = bmesh.new(); fbm = bmesh.new()
    for b in range(n_branch):
        p = Vector(start) + Vector((rv.uniform(-.1, .1), 0, 0))
        d = Vector((rv.uniform(-spread, spread), 0, 1)).normalized()
        steps = rv.randint(14, 24)
        for k in range(steps):
            d = (d + Vector((rv.uniform(-.35, .35), 0, rv.uniform(-.05, .25)))).normalized()
            q = p + d * height / 18; q.y = start[1] - .03
            r = .03 * (1 - k / steps) + .008
            m = Matrix.Translation((p + q) / 2) @ (q - p).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=r, radius2=r * .9, depth=(q - p).length, matrix=m)
            for _ in range(rv.randint(3, 5)):
                c = q + Vector((rv.uniform(-.18, .18), -rv.uniform(.03, .12), rv.uniform(-.1, .1)))
                s_ = rv.uniform(*leaf); ang = rv.uniform(0, 6.28)
                tl = Vector((math.cos(ang), 0, math.sin(ang))) * s_
                tw = Vector((-math.sin(ang), -.35, math.cos(ang))) * s_ * .6
                vs = [lbm.verts.new(c), lbm.verts.new(c + tl * .25 + tw * .9), lbm.verts.new(c + tl * .7 + tw * .8), lbm.verts.new(c + tl * 1.15), lbm.verts.new(c + tl * .7 - tw * .8), lbm.verts.new(c + tl * .25 - tw * .9)]
                lbm.faces.new(vs)
                if flowers and rv.random() < .45:   # 一簇小花
                    for _f in range(rv.randint(3, 6)):
                        fc = c + Vector((rv.uniform(-.06, .06), -.03, rv.uniform(-.06, .06)))
                        bmesh.ops.create_icosphere(fbm, subdivisions=1, radius=rv.uniform(.025, .04), matrix=Matrix.Translation(fc))
            p = q
    from_bm(bm, P + 'VineStem', M_WD2); from_bm(lbm, P + 'VineLeaf', M_LEAF)
    if flowers:
        from_bm(fbm, P + 'VineFlower', M_FLW.get(flowers, M_FLW['pink']))
    else:
        fbm.free()


def planter(fx, kind_='barrel', dy=.55):
    """門前花盆：木桶或陶缸裡一叢灌木花草"""
    x = fx * W / 2; y = -D / 2 - dy - R.uniform(0, .2)
    if kind_ == 'barrel':
        lathe(P + 'Barrel', [(.24, 0), (.28, .2), (.27, .42), (.26, .44)], (x, y, 0), M_WD, 18)
        for hz_ in (.08, .34):
            lathe(P + 'Hoop', [(.285, hz_), (.29, hz_ + .015), (.285, hz_ + .03)], (x, y, 0), M_WD2, 18)
        top = .44; rr = .26
    else:
        lathe(P + 'PotBig', [(.12, 0), (.2, .1), (.22, .3), (.2, .34)], (x, y, 0), M_POT, 16)
        top = .34; rr = .2
    bm_ = bmesh.new()
    for q in range(int(rr * 600)):
        a = R.uniform(0, 6.28); d_ = R.uniform(0, rr * 1.6); hh = R.uniform(.1, 1.0) * (1 - d_ / rr / 1.6 * .6)
        c = Vector((x + math.cos(a) * d_, y + math.sin(a) * d_ * .8, top + hh))
        bmesh.ops.create_icosphere(bm_, subdivisions=1, radius=R.uniform(.045, .08), matrix=Matrix.Translation(c) @ Matrix.Diagonal((1, 1, .55, 1)))
    from_bm(bm_, P + 'Bush', M_LEAF)
    if R.random() < .7:
        bm2 = bmesh.new()
        for q in range(40):
            a = R.uniform(0, 6.28); d_ = R.uniform(0, rr * 1.4)
            bmesh.ops.create_icosphere(bm2, subdivisions=1, radius=.035, matrix=Matrix.Translation((x + math.cos(a) * d_, y + math.sin(a) * d_ * .8, top + R.uniform(.3, .95))))
        from_bm(bm2, P + 'Bloom', M_CORN)


def rack(fx0, fx1, h=.55, dy=.45):
    """牆腳一張舊木板架（放東西／曬東西）"""
    x0, x1 = fx0 * W / 2, fx1 * W / 2
    for k in range(5):
        box(P + 'RackPlank', ((x0 + x1) / 2, -D / 2 - .12 - k * dy / 5, h), (x1 - x0, dy / 5 - .015, .04), M_WD, (R.uniform(-.03, .03), 0, 0))
    for xx in (x0 + .1, x1 - .1):
        for yy in (-D / 2 - .15, -D / 2 - dy + .05):
            box(P + 'RackLeg', (xx, yy, h / 2), (.07, .07, h), M_WD2)


def lattice_door(fx, width=1.45, height=2.2):
    """木門上半部的格扇，貼在已有的門板外。"""
    x = fx * W / 2; y = -D / 2 - .095
    for side in (-1, 1):
        box(P + 'DoorGridPost', (x + side * (width / 2 - .08), y, PL + height * .7), (.09, .045, height * .53), M_WD)
    for col in range(1, 9):
        xx = x - width / 2 + col * width / 9
        box(P + 'DoorGridV', (xx, y - .013, PL + height * .74), (.025, .025, height * .4), M_WD)
    for row in range(1, 6):
        zz = PL + height * .52 + row * height * .065
        box(P + 'DoorGridH', (x, y - .018, zz), (width - .12, .026, .027), M_WD)
    box(P + 'DoorPanelRail', (x, y - .02, PL + height * .48), (width, .06, .1), M_WD)


def rear_door(fx, width=1.05):
    """背面門：用正面座標建好後整組旋轉。"""
    x = fx * W / 2
    box(P + 'RearDoor', (x, -D / 2 - .06, PL + 1.05), (width, .1, 2.1), M_WD2)
    for k in range(3 if PL > .45 else 2):      # 12/06 背門也要有石階（不然門底下懸空）
        box(P + 'Step', (x, -D / 2 - .3 - (2 - k) * .3, (k + 1) * PL / 3 - PL / 6), (width + .6 - k * .15, .32, PL / 3 * (k + 1)), M_ST, bev=.03)
        set_attr(ALL[-1], 'tv', lambda co: .55)
    for side in (-1, 1):
        box(P + 'RearDoorJamb', (x + side * (width / 2 + .07), -D / 2 - .09, PL + 1.1), (.14, .16, 2.25), M_WD)
    box(P + 'RearDoorHead', (x, -D / 2 - .09, PL + 2.25), (width + .3, .16, .18), M_WD)


def hanging_lantern(fx, z, yoff=1.3):
    """12/06 圓竹格燈籠（設計圖 P4）：圓鼓形暖光燈罩、16 根彎竹條、上下 4 道竹箍、木蓋，吊繩。"""
    x = fx * W / 2; y = -D / 2 - yoff; H_ = .62; zc = z - .3; Rm = .25
    rr = lambda t: Rm * (.55 + .45 * math.sin(math.pi * t))
    cyl(P + 'LanternCord', (x, y, zc + H_ / 2 + .05), (x, y, z + .55), .012, M_WD, 6)
    lathe(P + 'LanternGlow', [(rr(k / 8) * .93, zc - H_ / 2 + H_ * k / 8 - zc) for k in range(9)], (x, y, zc), M_GLOW, 20)
    for k in range(16):
        a = 2 * math.pi * k / 16; pts = [Vector((x + math.cos(a) * rr(t / 6), y + math.sin(a) * rr(t / 6), zc - H_ / 2 + H_ * t / 6)) for t in range(7)]
        for p0, p1 in zip(pts, pts[1:]): cyl(P + 'LanternGrid', p0, p1, .009, M_WD2, 4)
    for t in (.08, .35, .65, .92):
        r_ = rr(t) + .004; zz = zc - H_ / 2 + H_ * t; q = [Vector((x + math.cos(2 * math.pi * k / 20) * r_, y + math.sin(2 * math.pi * k / 20) * r_, zz)) for k in range(21)]
        for p0, p1 in zip(q, q[1:]): cyl(P + 'LanternGrid', p0, p1, .008, M_WD2, 4)
    for zz, rc in ((zc + H_ / 2 + .02, rr(1) + .04), (zc - H_ / 2 - .02, rr(0) + .04)):
        cyl(P + 'LanternCap', (x, y, zz - .03), (x, y, zz + .03), rc, M_WD, 16)


def sill_pot(fx, z):
    """二樓木格窗窗台上的陶盆花。"""
    x = fx * W / 2; y = -D / 2 - .24
    box(P + 'PotSill', (x, y + .08, z - .03), (.7, .44, .08), M_WD)
    lathe(P + 'SillPot', [(.07, 0), (.13, .06), (.16, .26), (.17, .29)], (x, y, z), M_POT, 14)
    for k in range(18):
        a = k * 2.4; rr = .08 + .13 * (k % 3) / 2
        cyl(P + 'SillLeaf', (x, y, z + .27), (x + math.cos(a) * rr, y + math.sin(a) * rr * .55, z + .45 + R.uniform(0, .3)), .018, M_LEAF, 4, .04)


def side_porch(sign, door_fx=None):
    """側牆木棚：薄瓦簷、兩根支柱及可選的木格門。"""
    side_y = 0
    z = EAVE - .28
    tile_roof_plane((sign * (W / 2 + .02), side_y, z + .35), D - .25, 1.65,
                    (sign, 0, 0), 22, P + 'SidePorch', sag=.03)
    for y in (-D / 2 + .38, D / 2 - .38):
        cyl(P + 'SidePorchPost', (sign * (W / 2 + 1.25), y, 0),
            (sign * (W / 2 + 1.25), y, z), .08, M_WD, 10)
    cyl(P + 'SidePorchBeam', (sign * (W / 2 + 1.25), -D / 2 + .38, z),
        (sign * (W / 2 + 1.25), D / 2 - .38, z), .09, M_WD, 8)
    if door_fx is not None:
        side(rear_door, sign, door_fx * D / W, 1.4)
        side(lattice_door, sign, door_fx * D / W, 1.3)


if CFG.get('door_lattice'):
    lattice_door(CFG['door'][0], 1.45 if CFG['door'][1] == 'double' else .9)
for fx in CFG.get('porch_lanterns', []):
    hanging_lantern(fx, (F1 + .1) if ST == 2 else (EAVE - .6))
for fx, z in CFG.get('sill_pots', []):
    sill_pot(fx, z)
if CFG.get('side_porch'):
    side_porch(1, CFG.get('side_porch_door'))
for fx, fl, ww, hh, dark in CFG.get('side_win2', []):
    side(win, 1, fx * D / W, fl, ww, hh, 0, dark)
for fx, n in CFG.get('side_vines', []):
    side(big_vine, 1, (fx * D / 2, -D / 2 - .02, PL), n, 2.8, .7, seed + 71)
for fx in CFG.get('side_lanterns', []):
    n = len(ALL)
    side(hanging_lantern, 1, fx * D / W, EAVE - .75)
    scale = CFG.get('side_lantern_scale', 1)
    center = Vector((W / 2 + 1.3, fx * D / 2, EAVE - 1.0))
    sm = Matrix.Translation(center) @ Matrix.Scale(scale, 4) @ Matrix.Translation(-center)
    for o in ALL[n:]:
        o.matrix_world = sm @ o.matrix_world
for x0, x1, z, items in CFG.get('side_rods', []):
    n = len(ALL)
    side(hang_rod, 1, x0 * D / W, x1 * D / W, z, items)
    shift = Matrix.Translation((CFG.get('side_rod_offset', 0), 0, 0))
    for o in ALL[n:]:
        o.matrix_world = shift @ o.matrix_world

for (fx, kind_, *nr) in CFG.get('side_props', []):      # 12/06 側牆腳的甕、竹篩、籃（H09 設計圖 H1）
    side(do_prop, 1, fx * D / W, kind_, nr[0] if nr else None)


# ---- 12/06 從核心 gen 移植：sides / stalls / racks2 / flower_vines / doors2 等 ----
def side2(sg, fn, *a, **k):
    side(fn, sg, *a, **k)


def jar(fx, sc_=1.0, dy=.6):
    x = fx * W / 2; y = -D / 2 - dy
    lathe(P + 'Jar', [(.13 * sc_, 0), (.26 * sc_, .12 * sc_), (.3 * sc_, .36 * sc_), (.22 * sc_, .6 * sc_), (.15 * sc_, .66 * sc_), (.16 * sc_, .72 * sc_)], (x, y, 0), M_POT)


def basket_lean(fx, dy=.35):
    """靠牆斜放的大竹篩／竹簍"""
    x = fx * W / 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.45, depth=.05, location=(x, -D / 2 - dy, .46), rotation=(math.radians(72), 0, 0)); link(bpy.context.object, M_STRAW)
    lathe(P + 'Basket', [(.16, 0), (.22, .05), (.26, .36), (.27, .4)], (x + .45, -D / 2 - dy - .15, 0), M_STRAW, 18)


def pent(length, depth, pitch, z, braces=3):
    """牆上一道披簷（瓦）＋斜撐木"""
    tile_roof_plane((0, -D / 2 - .02, z), length, depth, (0, -1, 0), pitch, P + 'Pent', sag=.03)
    zb = z - depth * math.sin(math.radians(pitch))
    for k in range(braces):
        x = -length / 2 + .3 + k * (length - .6) / max(1, braces - 1)
        cyl(P + 'PentBrace', (x, -D / 2 - .02, zb - .7), (x, -D / 2 - depth * .8, zb + .02), .05, M_WD2, 6)
        box(P + 'PentBeamEnd', (x, -D / 2 - .25, zb + .1), (.12, .5, .14), M_WD2)


def open_shed(x0, x1, depth=2.3, z=2.75, pitch=20, rows=2):
    """12/07 靠牆開敞木棚（H08 E3）：瓦披簷、前排木柱＋斜撐、橫樑吊大把草藥、棚下矮桌放陶壺"""
    x0 *= W / 2; x1 *= W / 2; xm = (x0 + x1) / 2; L_ = x1 - x0
    tile_roof_plane((xm, -D / 2 - .02, z), L_ + .3, depth + .35, (0, -1, 0), pitch, P + 'ShedRoof', sag=.03)
    zb = z - depth * math.sin(math.radians(pitch)); yf = -D / 2 - depth
    npost = max(2, int(L_ / 1.6) + 1)
    for k in range(npost):
        x = x0 + .1 + k * (L_ - .2) / (npost - 1)
        cyl(P + 'ShedPost', (x, yf, -.05), (x, yf, zb + .02), .075, M_WD2, 8)
        cyl(P + 'ShedTie', (x, -D / 2 - .02, zb + .05 + (z - zb) * .1), (x, yf, zb), .05, M_WD2, 6)
        cyl(P + 'ShedBrace', (x, yf, zb - .55), (x + (.45 if k < npost - 1 else -.45), yf, zb - .02), .035, M_WD2, 6)
    cyl(P + 'ShedBeam', (x0 - .1, yf, zb - .02), (x1 + .1, yf, zb - .02), .07, M_WD2, 8)
    for r_ in range(rows):
        yy = yf + .15 + r_ * (depth - .5) / max(1, rows - 1) * .9; zz = zb - .05 + r_ * (z - zb) * .55 * (depth - .5) / depth
        cyl(P + 'ShedRod', (x0 + .05, yy, zz), (x1 - .05, yy, zz), .028, M_STRAW, 8)
        n_ = max(2, int(L_ / .38))
        for k in range(n_):
            bunch(Vector((x0 + .25 + k * (L_ - .5) / (n_ - 1) + R.uniform(-.05, .05), yy, zz - .03)), 'herb' if (k + r_) % 3 else 'lav', 1.0)
    tw = min(L_ - .6, 2.2); ty = -D / 2 - depth * .45
    box(P + 'ShedTable', (xm, ty, .72), (tw, .7, .06), M_WD2)
    for xx in (xm - tw / 2 + .08, xm + tw / 2 - .08):
        for yy in (ty - .28, ty + .28):
            cyl(P + 'ShedLeg', (xx, yy, 0), (xx, yy, .7), .03, M_WD2, 6)
    for k in range(3):
        planter_x = xm - tw / 2 + .35 + k * (tw - .7) / 2
        jar_ = [(.0, 0), (.09, .01), (.13, .1), (.12, .2), (.07, .27), (.05, .3)]
        try:
            lathe(P + 'ShedPot', [(r * (1 + .3 * (k == 1)), h * (1 + .4 * (k != 1))) for r, h in jar_], (planter_x, ty + R.uniform(-.1, .1), .75), M_POT, 16)
        except Exception as e:
            print('SHEDPOT', e)


def prop_shutter(fx, ww, hh, zc=None, ang=38):
    """12/07 支摘窗：窗上一片木格板，上緣鉸在窗頂，往外推開，用一根木棍撐著（H11 H2）"""
    x = fx * W / 2; zc = zc if zc is not None else PL + 1.35
    zh = zc + hh / 2 + .07; y0 = -D / 2 - .05; a = math.radians(ang); Lp = hh * .62
    d = Vector((0, -math.sin(a), -math.cos(a))); h0 = Vector((0, y0, zh)); xl, xr = x - ww / 2 - .06, x + ww / 2 + .06
    cyl(P + 'ShutHinge', (xl, y0, zh), (xr, y0, zh), .03, M_WD2, 6)
    for xx in (xl, xr):
        cyl(P + 'ShutStile', h0 + Vector((xx, 0, 0)), h0 + Vector((xx, 0, 0)) + d * Lp, .028, M_WD2, 4)
    bot = h0 + d * Lp
    cyl(P + 'ShutRail', (xl, bot.y, bot.z), (xr, bot.y, bot.z), .03, M_WD2, 4)
    n_ = int(Lp / .07)
    for k in range(1, n_):
        q = h0 + d * (k * Lp / n_)
        cyl(P + 'ShutSlat', (xl, q.y, q.z), (xr, q.y, q.z), .012, M_WD2, 4)
    for k in range(1, int((xr - xl) / .16)):
        xx = xl + k * (xr - xl) / int((xr - xl) / .16)
        cyl(P + 'ShutMull', h0 + Vector((xx, 0, 0)), bot + Vector((xx, 0, 0)), .011, M_WD2, 4)
    cyl(P + 'ShutProp', (x + ww * .3, y0 - .04, zc - hh / 2 - .02), (x + ww * .3, bot.y + .03, bot.z + .02), .018, M_WD2, 5)


for sg_k, SD in CFG.get('sides', {}).items():
    sg_ = int(sg_k)
    for a_ in SD.get('shutters', []):
        side2(sg_, prop_shutter, *a_)
    for (fx, fl, ww, hh, *rest) in SD.get('win2', []):
        side2(sg_, win, fx, fl, ww, hh, *rest)
    for (x0, x1, z, items) in SD.get('rods', []):
        side2(sg_, hang_rod, x0, x1, z, items)
    for (fx, kind_) in SD.get('planters', []):
        side2(sg_, planter, fx, kind_)
    for (fx, sc_) in SD.get('jars', []):
        side2(sg_, jar, fx, sc_)
    for fx in SD.get('baskets', []):
        side2(sg_, basket_lean, fx)
    if SD.get('pent'):
        side2(sg_, pent, D + .5, *SD['pent'])
    for (fx, n) in SD.get('vines', []):
        side2(sg_, big_vine, (fx * W / 2, -D / 2 - .02, PL), n, 2.4, .7, seed + int(fx * 10) + 90)
for (fx, sc_) in CFG.get('jars', []):
    jar(fx, sc_)
for fx in CFG.get('baskets', []):
    basket_lean(fx)

M_LAV = mat_simple(P + 'Lavender', [(.3, (.25, .12, .38)), (.7, (.45, .25, .6))], 30, .7, .3)
M_HERBG = mat_simple(P + 'HerbG', [(.3, (.16, .2, .06)), (.7, (.35, .38, .14))], 30, .7, .3)
M_BEAN = [mat_simple(P + 'BeanR', [(.3, (.22, .05, .04)), (.7, (.38, .1, .07))], 300, .5, .5),
          mat_simple(P + 'BeanW', [(.3, (.6, .55, .42)), (.7, (.8, .75, .62))], 300, .6, .5)]
CLOTHS = {'beige': M_CLOTH,
          'blue': mat_simple(P + 'ClothBlue', [(.45, (.07, .09, .2)), (.55, (.1, .13, .28)), (.62, (.55, .57, .66))], 14, .95, .1)}


def bunch(top, kind_, L_=.7):
    """吊著的一束：herb(綠)、lav(紫)、chili、corn"""
    if kind_ in ('herb', 'lav'):
        m = M_HERBG if kind_ == 'herb' else M_LAV
        cyl(P + 'Tie', top, top + Vector((0, 0, -.12)), .012, M_STRAW, 4)
        for q in range(48):
            a = q * 2.4; rr = .03 + .12 * (q % 6) / 5
            e_ = top + Vector((math.cos(a) * rr * 1.2, math.sin(a) * rr, -L_ * R.uniform(.7, 1)))
            cyl(P + 'Bunch', top + Vector((0, 0, -.1)), e_, .012, M_HERBG if kind_ == 'lav' else m, 4, .02)
            bmesh_tip = e_ + Vector((0, 0, .18))
            cyl(P + 'BunchTip', bmesh_tip, e_ - Vector((0, 0, .05)), .035, m, 5, .012)
    elif kind_ == 'chili':
        nq = int(L_ / .011)
        for q in range(nq):
            a = q * 2.39; p = top + Vector((0, 0, -q * .011)); r_ = .1 * (1 - (q / nq) ** 2 * .7)
            dvec = Vector((math.cos(a), math.sin(a) * .8, -.7)).normalized()
            cyl(P + 'Chili', p + Vector((math.cos(a), math.sin(a), 0)) * r_ * .3, p + dvec * .18, .024, M_CHILI, 6, .004)
    elif kind_ == 'corn':
        k_ = CFG.get('corn_size', 1.5)
        for q in range(2):
            a = (q - .5) * .5
            p1 = top + Vector((math.sin(a) * .06, 0, -.08))
            for hk in range(3):
                ha = hk * 2.1 + R.uniform(-.3, .3)
                cyl(P + 'Husk', p1 + Vector((0, 0, -.1 * k_)), p1 + Vector((math.cos(ha) * .08, math.sin(ha) * .05, .06)), .028 * k_, M_STRAW, 5, .005)
            cyl(P + 'Corn', p1 + Vector((0, 0, -.06)), p1 + Vector((math.sin(a) * .1, 0, -.42 * k_)), .055 * k_, M_CORN, 12, .035 * k_)


def stall_front(x0, x1, depth=1.6, cloth='beige', h_wall=2.6, h_front=2.0, shelves=True, goods='pots'):
    """房子前面的布篷攤：竹竿架、斜布篷（靠牆高、前面低）、兩層貨架擺陶罐竹簍"""
    x0 *= W / 2; x1 *= W / 2; yf = -D / 2 - depth
    mC = CLOTHS.get(cloth, M_CLOTH)
    for xx in (x0, x1):
        cyl(P + 'StallPost', (xx, yf, 0), (xx, yf, h_front + .15), .07, M_STRAW, 10)
        cyl(P + 'StallArm', (xx, -D / 2 - .05, h_wall), (xx, yf - .1, h_front - .02), .05, M_STRAW, 10)
        for zz in (h_front - .05, h_front + .05):   # 繩綁
            lathe(P + 'Rope', [(.075, -.03), (.085, 0), (.075, .03)], (xx, yf, zz), M_STRAW, 12)
    cyl(P + 'StallBeam', (x0 - .25, yf, h_front), (x1 + .25, yf, h_front), .06, M_STRAW, 10)
    nmid = int((x1 - x0) / 1.6)
    for k in range(1, nmid + 1):
        xx = x0 + (x1 - x0) * k / (nmid + 1)
        cyl(P + 'StallArm', (xx, -D / 2 - .05, h_wall), (xx, yf - .1, h_front - .02), .045, M_STRAW, 10)
    bm_ = bmesh.new(); nu, nv = 24, 8
    vv = [[bm_.verts.new((x0 - .15 + (x1 - x0 + .3) * i / nu, -D / 2 - .05 - (depth + .15) * j / nv,
                          h_wall + (h_front - .08 - h_wall) * j / nv - .06 * math.sin(math.pi * j / nv) - .04 * math.sin(math.pi * i / nu * 3) ** 2)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm_.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
    for i in range(nu):   # 前緣垂下的布邊（波浪）
        a_ = vv[i][nv]; b_ = vv[i + 1][nv]
        dz = .28 + .05 * math.sin(i * 1.3)
        c_ = bm_.verts.new(b_.co + Vector((0, -.02, -dz))); d_ = bm_.verts.new(a_.co + Vector((0, -.02, -dz)))
        bm_.faces.new((a_, b_, c_, d_))
    o = from_bm(bm_, P + 'Canopy', mC); o.modifiers.new('s', 'SOLIDIFY').thickness = .01
    if not shelves:
        return
    for z_ in (.45, 1.0):
        box(P + 'Shelf', ((x0 + x1) / 2, -D / 2 - depth * .45, z_), (x1 - x0 - .2, depth * .55, .04), M_WD)
        n_ = int((x1 - x0 - .3) / .3)
        for k in range(n_):
            if R.random() < .2:
                continue
            x = x0 + .25 + k * .3 + R.uniform(-.05, .05); y = -D / 2 - depth * .45 + R.uniform(-.2, .2)
            if goods == 'pots' and R.random() < .65:
                sc_ = R.uniform(.6, 1.1)
                lathe(P + 'SPot', [(.05 * sc_, 0), (.11 * sc_, .08 * sc_), (.12 * sc_, .2 * sc_), (.07 * sc_, .28 * sc_), (.06 * sc_, .31 * sc_)], (x, y, z_ + .02), M_POT, 12)
            else:
                lathe(P + 'SBsk', [(.08, 0), (.12, .03), (.14, .14), (.15, .15)], (x, y, z_ + .02), M_STRAW, 12)
    for xx in (x0 + .1, x1 - .1):
        for yy in (-D / 2 - .2, -D / 2 - depth * .8):
            box(P + 'ShelfLeg', (xx, yy, .5), (.05, .05, 1.0), M_WD2)


def dry_rack(x0, x1, dy=1.2, h=2.5, items=('lav', 'herb', 'corn', 'chili')):
    """前面一座曬架：兩根柱一根橫木，吊一排紫草藥、綠草藥、玉米、辣椒；下面放豆子竹篩"""
    x0 *= W / 2; x1 *= W / 2; y = -D / 2 - dy
    for xx in (x0, x1):
        cyl(P + 'RackPost', (xx, y, 0), (xx, y, h + .1), .06, M_WD, 8)
    cyl(P + 'RackBar', (x0 - .15, y, h), (x1 + .15, y, h), .045, M_WD, 8)
    n_ = int((x1 - x0) / .4)
    for k in range(n_):
        bunch(Vector((x0 + .15 + k * (x1 - x0 - .3) / max(1, n_ - 1), y, h - .03)), items[k % len(items)], R.uniform(.85, 1.15))
    for k in range(3):
        x = x0 + (x1 - x0) * (k + .5) / 3 + R.uniform(-.1, .1); yy = y - R.uniform(.2, .6)
        lathe(P + 'BeanBsk', [(.25, 0), (.35, .04), (.38, .16), (.4, .17)], (x, yy, 0), M_STRAW, 20)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=8, radius=.34, location=(x, yy, .1)); o = bpy.context.object; o.scale.z = .25; link(o, M_BEAN[k % 2])


def eave_row(x0, x1, z, kind_='corn', dy=.35):
    """簷下一整排吊掛（玉米一排、辣椒一排）"""
    x0 *= W / 2; x1 *= W / 2
    cyl(P + 'EaveRod', (x0, -D / 2 - dy, z), (x1, -D / 2 - dy, z), .03, M_WD2, 8)
    n_ = max(2, int((x1 - x0) / (.42 if kind_ == 'corn' else .22)))
    for k in range(n_):
        bunch(Vector((x0 + .1 + k * (x1 - x0 - .2) / max(1, n_ - 1), -D / 2 - dy, z - .03)), kind_, .8)


M_BLIND = mat_simple(P + 'BlindBamboo', [(.25, (.20, .12, .045)), (.5, (.36, .23, .09)), (.8, (.50, .34, .14))], 40, .75, .25)


def bamboo_blind(x0, x1, ztop, drop=.9, dy=1.5):
    """12/07 簷下竹簾：細竹條直排、三道麻繩編、下緣捲成一筒、兩條吊繩（H20 K5）"""
    x0 *= W / 2; x1 *= W / 2; y = -D / 2 - dy; zb = ztop - drop
    cyl(P + 'BlindBar', (x0 - .05, y, ztop), (x1 + .05, y, ztop), .022, M_WD2, 8)
    n_ = int((x1 - x0) / .03)
    for k in range(n_):
        x = x0 + .015 + k * (x1 - x0 - .03) / max(1, n_ - 1); w_ = R.uniform(-.004, .004)
        cyl(P + 'BlindSlat', (x + w_, y, ztop - .02), (x - w_, y + R.uniform(-.01, .01), zb + .06), .0165, M_BLIND, 5)
    for zz in [ztop - .06 - i * (drop - .16) / 3 for i in range(4)]:
        cyl(P + 'BlindCord', (x0, y - .012, zz), (x1, y - .012, zz), .0035, M_STRAW, 4)
    sag = R.uniform(-.015, .015)
    cyl(P + 'BlindRoll', (x0 - .02, y - .02, zb + .03), (x1 + .02, y - .02, zb + .03 + sag), .085, M_BLIND, 16, .01)
    for f in (.18, .82):
        x = x0 + (x1 - x0) * f
        cyl(P + 'BlindTie', (x, y - .03, ztop + .01), (x, y - .1, zb + .03), .006, M_STRAW, 4)
        cyl(P + 'BlindTie', (x, y + .03, ztop + .01), (x, y + .05, zb + .03), .006, M_STRAW, 4)


def hang_lantern(fx, z, dy=.5, sc=1.0, round_=0):
    x = fx * W / 2; y = -D / 2 - dy
    if round_:      # 12/07 圓鼓形木格燈籠（H25 P4）：發光球身＋經線木條＋三道環
        R0, H0 = .22 * sc, .42 * sc; zc_ = z - .05 - H0 / 2 + .1
        cyl(P + 'LanArm', (x, -D / 2, z + .3), (x, y, z + .3), .035, M_WD2, 6)
        cyl(P + 'LanStr', (x, y, z + .3), (x, y, zc_ + H0 / 2 + .04), .008, M_STRAW, 4)
        prof = [(R0 * (.55 + .45 * math.sin(math.pi * t / 8)), H0 * t / 8) for t in range(9)]
        lathe(P + 'LanBody', [(r * .96, h) for r, h in prof], (x, y, zc_ - H0 / 2), M_GLOW, 20)
        for k in range(12):
            a = k * math.tau / 12
            for t in range(8):
                (r1, h1), (r2, h2) = prof[t], prof[t + 1]
                cyl(P + 'LanRib', (x + r1 * math.cos(a), y + r1 * math.sin(a), zc_ - H0 / 2 + h1), (x + r2 * math.cos(a), y + r2 * math.sin(a), zc_ - H0 / 2 + h2), .011 * sc, M_WD2, 4)
        for t in (0, 2, 4, 6, 8):
            r_, h_ = prof[t]
            for k in range(16):
                a1, a2 = k * math.tau / 16, (k + 1) * math.tau / 16
                cyl(P + 'LanRing', (x + r_ * math.cos(a1), y + r_ * math.sin(a1), zc_ - H0 / 2 + h_), (x + r_ * math.cos(a2), y + r_ * math.sin(a2), zc_ - H0 / 2 + h_), .013 * sc, M_WD2, 4)
        return
    cyl(P + 'LanArm', (x, -D / 2, z + .3), (x, y, z + .3), .03, M_WD2, 6)
    cyl(P + 'LanStr', (x, y, z + .3), (x, y, z + .15), .006, M_STRAW, 4)
    box(P + 'LanBody', (x, y, z - .05), (.24, .24, .32), M_GLOW, bev=.01)
    for dx_ in (-.12, .12):
        for dy_ in (-.12, .12):
            box(P + 'LanRib', (x + dx_, y + dy_, z - .05), (.025, .025, .34), M_WD2)
    box(P + 'LanTop', (x, y, z + .13), (.32, .32, .04), M_WD2)


def door_at(fx, kind_='single', eave=True):
    dx_ = fx * W / 2; dw_ = 1.5 if kind_ == 'double' else .95
    box(P + 'Door', (dx_, -D / 2 - .03, PL + 1.0), (dw_, .08, 2.0), M_WD2)
    for s_ in (-1, 1):
        box(P + 'DoorJamb', (dx_ + s_ * (dw_ / 2 + .08), -D / 2 - .07, PL + 1.1), (.15, .14, 2.25), M_WD)
    box(P + 'DoorHead', (dx_, -D / 2 - .07, PL + 2.25), (dw_ + .4, .16, .17), M_WD)
    for k in range(3):
        box(P + 'Step', (dx_, -D / 2 - .3 - (2 - k) * .3, (k + 1) * PL / 3 - PL / 6), (dw_ + .8 - k * .15, .32, PL / 3 * (k + 1)), M_ST, bev=.03)
        set_attr(ALL[-1], 'tv', lambda co: .55)
    if eave:
        tile_roof_plane((dx_, -D / 2 - .03, min(PL + 2.95, EAVE - .45)), dw_ + 1.2, 1.0, (0, -1, 0), 24, P + 'DoorEave', sag=.02)
        for s_ in (-1, 1):
            cyl(P + 'DoorBrace', (dx_ + s_ * (dw_ / 2 + .3), -D / 2 - .02, PL + 2.0), (dx_ + s_ * (dw_ / 2 + .3), -D / 2 - .75, PL + 2.6), .045, M_WD2, 6)


def pot_bench(fx, n=5):
    x = fx * W / 2; y = -D / 2 - .45
    box(P + 'PBench', (x, y, .55), (1.3, .4, .06), M_WD)
    for dx_ in (-.55, .55):
        box(P + 'PBLeg', (x + dx_, y, .27), (.07, .34, .54), M_WD2)
    for k in range(n):
        sc_ = R.uniform(.7, 1.1); xx = x - .5 + k * 1.0 / max(1, n - 1)
        lathe(P + 'BPot', [(.06 * sc_, 0), (.13 * sc_, .1 * sc_), (.14 * sc_, .22 * sc_), (.08 * sc_, .3 * sc_), (.07 * sc_, .33 * sc_)], (xx, y, .58), M_POT, 12)
    for k in range(3):
        lathe(P + 'BJar', [(.1, 0), (.2, .1), (.22, .3), (.14, .44), (.12, .48)], (x - .4 + k * .4, y + R.uniform(-.05, .05), 0), M_POT, 14)


def wall_sieve(fx, z):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.32, depth=.04, location=(fx * W / 2, -D / 2 - .05, z), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_STRAW)
    lathe(P + 'SieveRim', [(.3, -.03), (.34, 0), (.3, .03)], (fx * W / 2, -D / 2 - .05, z), M_STRAW, 24)
    ALL[-1].rotation_euler = (math.pi / 2, 0, 0)


def basket_row(x0, x1, z, dy=1.6):
    """布篷下一排吊著的竹簍"""
    x0 *= W / 2; x1 *= W / 2
    n_ = int((x1 - x0) / .35)
    for k in range(n_):
        x = x0 + .2 + k * (x1 - x0 - .4) / max(1, n_ - 1)
        cyl(P + 'BStr', (x, -D / 2 - dy, z), (x, -D / 2 - dy, z - .15), .006, M_STRAW, 4)
        lathe(P + 'HBsk', [(.02, -.35), (.11, -.3), (.14, -.18), (.1, -.06), (.06, 0)], (x, -D / 2 - dy, z - .15), M_STRAW, 14)


for sg_k, SD in CFG.get('sides', {}).items():   # 山牆／側牆開門
    for a_ in SD.get('doors2', []):
        side2(int(sg_k), door_at, *a_)
for SDX, fnw in ((CFG, lambda f, *a, **k: f(*a, **k)), (CFG.get('back', {}), back)):
    for a_ in SDX.get('doors2', []):
        fnw(door_at, *a_)
    for a_ in SDX.get('pot_benches', []):
        fnw(pot_bench, *a_)
    for a_ in SDX.get('wall_sieves', []):
        fnw(wall_sieve, *a_)
    for a_ in SDX.get('basket_rows', []):
        fnw(basket_row, *a_)
    for (fx, n, col) in SDX.get('flower_vines', []):
        fnw(big_vine, (fx * W / 2, -D / 2 - .02, PL), n, 2.6 if ST == 1 else 4.6, .8, seed + int(fx * 10) + 70, flowers=col)
for a_ in CFG.get('stalls', []):
    stall_front(*a_[:3], **(a_[3] if len(a_) > 3 else {}))
for a_ in CFG.get('racks2', []):
    dry_rack(*a_[:2], **(a_[2] if len(a_) > 2 else {}))
for a_ in CFG.get('eave_rows', []):
    eave_row(*a_)
for a_ in CFG.get('lanterns2', []):
    hang_lantern(*a_)
for a_ in CFG.get('blinds', []):
    bamboo_blind(*a_)
for a_ in CFG.get('shutters', []):
    prop_shutter(*a_)
for sg_k, SD in CFG.get('sides', {}).items():
    for a_ in SD.get('eave_rows', []):
        side2(int(sg_k), eave_row, *a_)
    for a_ in SD.get('stalls', []):
        side2(int(sg_k), stall_front, *a_[:3], **(a_[3] if len(a_) > 3 else {}))
for a_ in CFG.get('back', {}).get('racks2', []):
    back(dry_rack, *a_[:2], **(a_[2] if len(a_) > 2 else {}))
for a_ in CFG.get('back', {}).get('stalls', []):
    back(stall_front, *a_[:3], **(a_[3] if len(a_) > 3 else {}))
for a_ in CFG.get('back', {}).get('lanterns2', []):
    back(hang_lantern, *a_)
for a_ in CFG.get('back', {}).get('sheds', []):
    back(open_shed, *a_)
for a_ in CFG.get('sheds', []):
    open_shed(*a_)


for (fx, fl, ww, hh, *rest) in CFG.get('win2', []):
    win(fx, fl, ww, hh, *rest)
for (x0, x1, z, items) in CFG.get('rods', []):
    hang_rod(x0, x1, z, items)
for (fx, kind_) in CFG.get('planters', []):
    planter(fx, kind_)
B = CFG.get('back', {})
if B.get('door') is not None:
    back(rear_door, B['door'][0], *(B['door'][1:]))
for (fx, fl, ww, hh, *rest) in B.get('win2', []):
    back(win, fx, fl, ww, hh, *rest)
for (x0, x1, z, items) in B.get('rods', []):
    back(hang_rod, x0, x1, z, items)
for (fx, n) in B.get('vines', []):
    back(big_vine, (fx * W / 2, -D / 2 - .02, PL), n, 2.6 if ST == 1 else 4.2, .7, seed + int(fx * 10) + 50)
for r_ in B.get('racks', []):
    back(rack, *r_)
for (fx, kind_) in B.get('planters', []):
    back(planter, fx, kind_)
for (fx, kind_, *nr) in B.get('props', []):      # 12/06 背面門口的甕、盆栽（H04 設計圖 N1）
    back(do_prop, fx, kind_, nr[0] if nr else None)

build_plaster(cell=.06, seed=seed, peel_lo=.0, peel_hi=-.22, thr=.62)   # 設計圖的牆大多完整，只有牆腳零星剝落
_gbsdf = next(n for n in M_GLOW.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_gbsdf.inputs['Base Color'].default_value = (.5, .22, .06, 1); _gbsdf.inputs['Emission Color'].default_value = (1, .5, .16, 1); _gbsdf.inputs['Emission Strength'].default_value = 2.2
# 瓦上苔：設計圖是一塊塊黃綠苔（不是暗橄欖）
if CFG.get('moss', 0):
    for m in bpy.data.materials:
        if not m.use_nodes or 'Tile' not in m.name:
            continue
        nt = m.node_tree
        for nd in list(nt.nodes):
            if nd.type == 'MIX_RGB' and all(abs(a - b) < 1e-3 for a, b in zip(tuple(nd.inputs[2].default_value)[:3], (.08, .10, .035))):
                nd.inputs[2].default_value = (.20, .20, .05, 1)
                fac_src = nd.inputs[0].links[0].from_socket if nd.inputs[0].links else None
                tc_ = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = .7
                nt.links.new(tc_.outputs['Object'], nz.inputs['Vector'])
                rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .6 - CFG['moss'] * .05; rp.color_ramp.elements[1].position = .65 - CFG['moss'] * .05
                nt.links.new(nz.outputs['Fac'], rp.inputs[0])
                mx2 = nt.nodes.new('ShaderNodeMath'); mx2.operation = 'MAXIMUM'
                nt.links.new(rp.outputs['Color'], mx2.inputs[0])
                if fac_src:
                    nt.links.new(fac_src, mx2.inputs[1])
                nt.links.new(mx2.outputs[0], nd.inputs[0])
# 灰泥色：設計圖是乾淨的米白石灰牆（不是土黃）
for m in bpy.data.materials:
    if m.name.startswith(('QX_PlasterShell', 'QX_PlasterScan')) and m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type == 'MIX_RGB' and nd.blend_type == 'MIX' and all(abs(a - b) < 1e-3 for a, b in zip(tuple(nd.inputs[2].default_value)[:3], (.80, .70, .54))):
                nd.inputs[2].default_value = tuple(CFG.get('plaster', (.88, .83, .72))) + (1,)
            if nd.type == 'HUE_SAT' and abs(nd.inputs['Value'].default_value - 1.05) < 1e-3:
                nd.inputs['Saturation'].default_value = CFG.get('plaster_sat', .55); nd.inputs['Value'].default_value = 1.18
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print(SLOT, 'TRIS', tri)

if 'render' in argv:
    bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
    sun.data.energy = 6.5; sun.data.color = (1, .74, .48); sun.rotation_euler = (math.radians(62), 0, math.radians(-35))
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
    bpy.ops.mesh.primitive_plane_add(size=40)
    sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e:
        print(e)
    sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    bpy.ops.object.camera_add(location=(-W * .45, -max(W, 8) * 1.45, 2.0)); c = bpy.context.object; c.data.lens = 28
    c.rotation_euler = (Vector((0, 0, EAVE * .6)) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = 1200, 850
    sc.render.filepath = OUT + f'{SLOT}.png'; bpy.ops.render.render(write_still=True)
if 'save' in argv:
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or o.name.startswith('Plane'):
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'{SLOT}.blend')
print('GEN DONE', SLOT)
