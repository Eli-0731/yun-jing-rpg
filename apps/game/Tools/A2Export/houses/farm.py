# A2 田寮農舍（照設計圖 F1）：矮四坡黑瓦、剝落灰泥、側門、柴堆、大竹簍、雞籠、曬穀架、曬衣竿。正面朝 -y，原點在屋子正中地面
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
V2 = 'v2' in sys.argv; NAME = 'A2_FARM2' if V2 else 'A2_FARM'; import hk
if V2: hk.RG = RG = np.random.default_rng(91)
P_ = lambda n, *a: Acc('FARM_' + n, mat_plain('HK_' + n, *a))
WALL = Acc('FARM_Wall', mat_wall()); TILE = Acc('FARM_Tile', mat_tile()); WOOD = Acc('FARM_Wood', mat_wood()); ST = Acc('FARM_Stone', mat_stone()); DARK = P_('Dark', (.012, .009, .006), (.022, .016, .010)); GREY = P_('Mortar', (.10, .088, .070), (.19, .165, .13), 9, .95)
STRAW = P_('Straw', (.13, .078, .024), (.23, .145, .050), 30, .85); BAM = P_('BambooDry', (.11, .072, .024), (.22, .15, .055), 12, .6); GRAIN = P_('Grain', (.20, .120, .016), (.36, .225, .036), 55, .95, 1., .012); BARK = Acc('FARM_Bark', mat_bark()); END = Acc('FARM_LogEnd', mat_logend())
C1 = P_('ClothCream', (.24, .21, .150), (.33, .29, .215), 3, .95, .3, .003); C2 = P_('ClothRust', (.135, .050, .028), (.195, .078, .045), 3, .95, .3, .003); HEN = P_('Hen', (.13, .038, .010), (.27, .092, .022), 22, .85, .8, .008); RED = P_('HenRed', (.42, .02, .012), (.55, .035, .02), 9, .6); LEG = P_('HenLeg', (.45, .28, .06), (.58, .38, .10), 9, .6)
for a in (C1, C2): a.mat.use_backface_culling = False
BX, BY, H = 2.75, 2.15, 2.55
wn = (-.30, 1.62, .68, .70); DY0, DY1, DZ = -.55, .50, 2.02
wall(WALL, (-BX, -BY, .10), (1, 0, 0), BX * 2, H, [(wn[0] - wn[2] / 2 + BX, wn[0] + wn[2] / 2 + BX, wn[1] - wn[3] / 2 - .1, wn[1] + wn[3] / 2 - .1)], 21 + 10 * V2, .30); wall(WALL, (BX, -BY, .10), (0, 1, 0), BY * 2, H, [(DY0 + BY, DY1 + BY, -1, DZ - .1)], 22 + 10 * V2, .34); wall(WALL, (BX, BY, .10), (-1, 0, 0), BX * 2, H, [], 23, .34, .03); wall(WALL, (-BX, BY, .10), (0, -1, 0), BY * 2, H, [], 24, .34)
window(WOOD, DARK, (wn[0], -BY, wn[1]), (1, 0, 0), wn[2], wn[3], nx=5, ny=2, fr=.095, dep=.09, double=False)
for y in (DY0 - .06, DY1 + .06): beam(WOOD, (BX + .02, y, .05), (BX + .02, y, DZ + .08), .15, .15, up=(1, 0, 0), wob=.008)
beam(WOOD, (BX + .03, DY0 - .28, DZ + .05), (BX + .03, DY1 + .28, DZ + .05), .16, .17); beam(WOOD, (BX, DY0, .12), (BX, DY1, .12), .20, .10)
DARK.add([(BX - .9, DY0 - .2, .1), (BX - .9, DY1 + .2, .1), (BX - .9, DY1 + .2, 2.3), (BX - .9, DY0 - .2, 2.3)], [[0, 1, 2, 3]])
for y in (DY0 - .1, DY1 + .1): DARK.add([(BX - .9, y, .1), (BX - .02, y, .1), (BX - .02, y, 2.3), (BX - .9, y, 2.3)], [[0, 1, 2, 3]])
for i in range(4): a = 1.12; q = i * .235 + .13; d = V3(math.sin(a), 0, 0) * 0 + V3(-math.cos(.35), math.sin(.35) * 0, 0); x = BX - .06 - q * math.cos(.50); y = DY1 - .03 - q * math.sin(.50); beam(WOOD, (x, y, .16), (x, y, DZ - .02), .228, .042, up=(math.sin(.50), -math.cos(.50), 0), wob=.003)      # 半開的木門
for a, b in rect(BX + .02, BY + .02): beam(WOOD, (*a, H + .12), (*b, H + .12), .17, .17, wob=.010); course(ST, a, b, .08, .26, .36, .06)
stone(ST, (BX + .55, -.02, .06), (.55, 1.25, .17), rough=.06); stone(ST, (BX + 1.02, .05, .02), (.45, 1.0, .11), rough=.06)
hip_roof(TILE, WOOD, GREY, BX + .80, BY + .80, 2.70, 1.15, 0, 4.52, .10, .10, .52, 1.3)
# ---- 柴堆：斷面朝前 ----
px, py, r0 = .55, -BY - 1.35, .098; n = 13
for row in range(8):
    k = n - row - (row > 3) - (row > 5)
    for i in range(k):
        r = r0 * RG.uniform(.74, 1.10); x = px + (i - (k - 1) / 2) * r0 * 2.03 + RG.normal(0, .010); z = r0 + row * r0 * 1.76 + RG.normal(0, .006); y = py + RG.normal(0, .045); L = RG.uniform(.95, 1.10); log(BARK, END, (x, y - L / 2, z), (x + RG.normal(0, .012), y + L / 2, z + RG.normal(0, .010)), r)
# ---- 大竹簍 ----
bx, by = 2.35, -BY - 1.15; basket(STRAW, (bx, by, 0), .43, .92, .55); lathe(STRAW, (bx, by, .90), [(.445, 0), (.42, .06), (.24, .13), (.06, .15), (.055, .20), (0, .21)], 30, .5)
for sg in (-1, 1):
    P = [V3(bx + sg * .10 * math.cos(t) * 1.6, by, 1.05 + .16 * math.sin(t)) for t in np.linspace(0, math.pi, 9)] if sg > 0 else []
    for a, b in zip(P[:-1], P[1:]): pole(BAM, a, b, .013, sides=7, wob=0, seg=1)
# ---- 雞籠 ----
cx, cy, cw, cd, ch = 4.55, -BY - .95, 2.5, 1.15, .82
for x in (-1, 1):
    for y in (-1, 1): pole(WOOD, (cx + x * cw / 2, cy + y * cd / 2, -.05), (cx + x * cw / 2, cy + y * cd / 2, ch + .05), .038, sides=9)
for z in (.10, .46, ch):
    for a, b in rect(cw / 2, cd / 2): pole(BAM, V3(cx + a[0], cy + a[1], z), V3(cx + b[0], cy + b[1], z), .020, sides=7, wob=.004)
for a, b in rect(cw / 2, cd / 2):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); m = int(L / .088)
    for i in range(1, m): f = i / m; x, y = cx + a[0] + (b[0] - a[0]) * f, cy + a[1] + (b[1] - a[1]) * f; pole(BAM, (x, y, .04), (x + RG.normal(0, .006), y, ch), .0095, sides=6, wob=.003, seg=.4)
pole(WOOD, (cx - cw / 2 - .18, cy, ch + .36), (cx + cw / 2 + .18, cy, ch + .36), .032, sides=9)
for sg in (-1, 1):
    m = 26
    for i in range(m): x = cx - cw / 2 - .16 + (cw + .32) * i / (m - 1); beam(STRAW if i % 3 else BAM, (x, cy, ch + .40 + RG.uniform(0, .012)), (x + RG.normal(0, .012), cy + sg * (cd / 2 + .20 + RG.uniform(-.03, .03)), ch + .02 + RG.uniform(0, .012)), .100, .020, wob=.006, ch=.006, tone=RG.uniform(.1, .9))
    for t in (.33, .72): pole(BAM, (cx - cw / 2 - .18, cy + sg * (cd / 2 + .2) * t, ch + .42 - .38 * t + .02), (cx + cw / 2 + .18, cy + sg * (cd / 2 + .2) * t, ch + .42 - .38 * t + .02), .015, sides=7)
def hen(c, rot, s=1.):
    c = V3(*c); f = V3(math.cos(rot), math.sin(rot), 0); l = V3(-f[1], f[0], 0); K = [(-.20, .335, .012, .015), (-.17, .325, .045, .055), (-.10, .285, .082, .092), (.0, .255, .098, .108), (.08, .270, .086, .098), (.125, .315, .060, .072), (.145, .370, .040, .046), (.155, .415, .033, .036), (.165, .445, .034, .034), (.190, .455, .022, .022), (.200, .455, .004, .004)]; V = []; m = 14
    for i, (x, z, w, h) in enumerate(K):
        g = np.array([K[min(i + 1, len(K) - 1)][0] - K[max(i - 1, 0)][0], K[min(i + 1, len(K) - 1)][1] - K[max(i - 1, 0)][1]]); g = g / np.linalg.norm(g)
        for j in range(m + 1): an = j / m * 2 * math.pi; V.append(c + s * (f * (x - g[1] * math.sin(an) * h) + l * math.cos(an) * w + Z * (z + g[0] * math.sin(an) * h)))
    HEN.add(V, grid_f(len(K), m + 1)[:, ::-1])
    for k in range(-4, 5):       # 尾羽
        a = .35 + abs(k) * .05; b0 = c + s * (f * -.15 + Z * .32 + l * k * .008); d = -f * math.cos(.9 - abs(k) * .10) + Z * math.sin(.9 - abs(k) * .10) + l * k * .07; sd = nrm(np.cross(d, l + f * .2)); w = .022 * s; HEN.add([b0 - f * w * .6, b0 + f * w * .6, b0 + d * .11 * s + f * w, b0 + d * .19 * s, b0 + d * .11 * s - f * w], [[0, 1, 2, 4], [4, 2, 3, -1]], None, .05)
    for sg in (-1, 1):       # 翅、腳
        V = [c + s * (f * x + l * sg * (y) + Z * z) for x, y, z in ((.07, .092, .30), (.0, .108, .325), (-.12, .085, .33), (-.19, .055, .30), (-.10, .105, .245), (.02, .112, .235))]; HEN.add(V, [[0, 1, 5, -1], [1, 2, 4, 5], [2, 3, 4, -1]], None, .25)
        k0 = c + s * (l * sg * .045 + Z * .18 - f * .01); k1 = c + s * (l * sg * .048 + Z * .008 + f * .015); pole(LEG, k0, k1, .010 * s, sides=6, wob=0)
        for t in (-.5, 0, .5): pole(LEG, k1, k1 + s * .065 * (f * math.cos(t) + l * math.sin(t)), .006 * s, .003, sides=5, wob=0)
    for x, z, r in ((.150, .485, .014), (.166, .492, .017), (.182, .486, .013)): lathe(RED, c + s * (f * x + Z * (z - .012)), [(0, 0), (r * s * .6, .006 * s), (r * s * .55, .018 * s), (0, .03 * s)], 7)
    lathe(RED, c + s * (f * .190 + Z * .405), [(0, 0), (.009 * s, .008 * s), (.007 * s, .03 * s), (0, .036 * s)], 7); pole(LEG, c + s * (f * .195 + Z * .455), c + s * (f * .232 + Z * .447), .010 * s, .002, sides=6, wob=0)
hen((cx - .30, cy - .22, 0), -2.7, 1.05); hen((cx + .42, cy - .18, 0), -.5, 1.); hen((cx + .85, cy + .2, 0), 2.2, .95)
# ---- 曬穀架 ×2 ----
for k, x0 in enumerate((-3.95, -1.85)[:1 if V2 else 2]):
    w, d, y0, zf, zb = 1.95, 1.45, -BY - 1.45, .28, .86; u = V3(1, .02, 0); b0 = V3(x0, y0 - d / 2, zf); b1 = V3(x0, y0 + d / 2, zb); s = b1 - b0; g = []; q, m = 34, 26
    for i in range(q):
        for j in range(m): a, b = i / (q - 1), j / (m - 1); e = min(a, 1 - a, b, 1 - b); g.append(b0 + u * (a - .5) * w * .94 + s * (.03 + b * .94) + Z * (.030 + .035 * min(1, e / .06) + .020 * noise.noise(Vector((a * 9 + k * 7, b * 7, 1))) + .008 * noise.noise(Vector((a * 40, b * 30, k))) - .02 * (b > .97)))
    GRAIN.add(g, grid_f(q, m), None, .5 + .2 * k)
    for f in np.linspace(0, 1, 9): pole(BAM, b0 - u * w / 2 + s * f - Z * .012, b0 + u * w / 2 + s * f - Z * .012, .014, sides=7, wob=.004)
    for f in (-.5, .5): pole(BAM, b0 + u * w * f - nrm(s) * .10, b1 + u * w * f + nrm(s) * .10, .026, sides=8); pole(BAM, b1 + u * w * f + Z * .03, V3(*(b1 + u * w * f)[:2], -.05) + V3(0, .12, 0), .022, sides=8); pole(BAM, b0 + u * w * f + Z * .03, V3(*(b0 + u * w * f)[:2], -.05), .022, sides=8)
    pole(BAM, b0 - u * (w / 2 + .06) + Z * .035, b0 + u * (w / 2 + .06) + Z * .035, .024, sides=8); pole(BAM, b1 - u * (w / 2 + .06) + Z * .035, b1 + u * (w / 2 + .06) + Z * .035, .024, sides=8)
if not V2:
    # ---- 曬衣竿 ----
    lx, ly = -7.15, -BY - 1.2
    for x in (lx - 1.65, lx + 1.65):
        for sg in (-1, 1): pole(WOOD, (x + sg * .10, ly + sg * .46, -.08), (x - sg * .05, ly - sg * .10, 2.18), .042, .034, 9)
        pole(WOOD, (x + .42 * (1 if x > lx else -1), ly, -.05), (x, ly, 1.95), .034, .028, 9)
    pole(WOOD, (lx - 2.0, ly, 1.98), (lx + 2.0, ly, 2.02), .034, .028, 10)
    def drape(A, x, w, h, seed):
        a, b = 34, 46; V = []; hb = h * .62; T = h + hb
        for i in range(a):
            for j in range(b):
                u, t = i / (a - 1) - .5, j / (b - 1) * T; dn = abs(t - hb); f = 1 if t > hb else -1; k = min(1, dn / .10); y = -f * (.036 * min(1, dn / .05) + .035 * dn) ; z = 2.045 - max(0, dn - .03) - (.0 if dn > .05 else 0)
                y += k * .035 * dn * math.sin(u * 15 + seed) * 1.3 + k * .03 * noise.noise(Vector((u * 4 + seed, dn * 2, f))); V.append((x + u * w * (1 - .05 * dn), ly + y, z + .02 * u * u))
        A.add(V, grid_f(a, b), None, .5)
    drape(C1, lx - .62, 1.12, 1.18, 1.); drape(C2, lx + .78, 1.05, 1.02, 4.)
else:       # 第二戶：左側搭棚放農具、竹簍
    x0, x1, y0, y1 = -BX - 2.5, -BX - .05, -1.6, 1.9
    for y in (y0, y1): beam(WOOD, (x0 + .1, y, -.05), (x0 + .1, y, 1.92), .14, .14, up=(0, 1, 0), wob=.012); beam(WOOD, (x0, y, 1.90), (x1, y, 2.30), .11, .13)
    beam(WOOD, (x0 + .1, y0 - .2, 1.92), (x0 + .1, y1 + .2, 1.92), .12, .13)
    f = roof_face(TILE, (x0 - .35, y1 + .3, 1.94), (x0 - .35, y0 - .3, 1.94), (x1, y1 + .3, 2.42), (x1, y0 - .3, 2.42), .03, 0, moss=.75, B=WOOD); rafters(WOOD, f, inn=2.6)
    for z in (.45, .95): beam(WOOD, (x0 + .1, y0, z), (x0 + .1, y1, z), .07, .09)
    for i in range(12): y = y0 + .2 + i * .28; beam(WOOD, (x0 + .1, y, .05), (x0 + .1, y, 1.2), .05, .04, up=(1, 0, 0), wob=.006)
    for x, y, r, h in ((-3.6, .2, .33, .62), (-4.35, .5, .28, .42), (-3.45, 1.05, .26, .36), (-4.5, -.5, .30, .30)): basket(STRAW, (x, y, 0), r, h, RG.uniform(.3, .8))
    for k, x in enumerate((-2.95, -3.10, -3.28)): pole(WOOD, (x, 1.7 + .02 * k, 0), (x - .05, 1.98, 1.75), .017, .015, 8)
C = finish([(WALL, None), (TILE, 38), (WOOD, 32), (ST, 50), (DARK, None), (GREY, None), (STRAW, 50), (BAM, 50), (GRAIN, None), (BARK, 60), (END, None), (C1, None), (C2, None), (HEN, 45), (RED, None), (LEG, None)], NAME)
bpy.ops.wm.save_as_mainfile(filepath=HD + NAME + '.blend')
if 'shot' in sys.argv: studio([(NAME[3:].lower() + '_front', (4.6, -24., 2.0), (-1.45, -1, 1.9), 48, (1250, 500)), (NAME[3:].lower() + '_near', (7.4, -9.6, 1.65), (2.2, -1.5, 1.35), 32, (1240, 790)), (NAME[3:].lower() + '_side', (-9.5, -9.8, 2.0), (-1.5, -1.5, 1.4), 30, (1240, 790))])
