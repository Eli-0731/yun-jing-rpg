# A2 茶亭＋茶攤（照設計圖 T1）：四柱四坡石板瓦亭、石砌茶桌、爐子水壺、長凳；旁邊木板茶攤、紅布篷、茶幌。正面朝 -y，原點在亭子正中地面
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
P_ = lambda n, *a: Acc('TEA_' + n, mat_plain('HK_' + n, *a))
TILE = Acc('TEA_Tile', mat_tile()); WOOD = Acc('TEA_Wood', mat_wood()); ST = Acc('TEA_Stone', mat_slab()); GREY = P_('Mortar', (.10, .088, .070), (.19, .165, .13), 9, .95); IRON = P_('Iron', (.012, .011, .010), (.040, .034, .028), 14, .55, .5, .004); CUP = P_('Cup', (.36, .33, .27), (.50, .47, .40), 5, .35, .1, .002)
POT = P_('Pot', (.150, .078, .026), (.300, .165, .060), 7, .40, .25, .004); STRAW = P_('Straw', (.13, .078, .024), (.23, .145, .050), 30, .85); LEAF = P_('TeaLeaf', (.030, .060, .008), (.090, .150, .020), 40, .8, 1., .01); AWN = P_('Awning', (.070, .008, .006), (.150, .018, .012), 2.2, .95, .4, .003); AWN.mat.use_backface_culling = False
FLAG = Acc('TEA_Flag', mat_cloth('HK_FlagTea', HD + 'flag_tea.png')); EMB = Acc('TEA_Ember', mat_glow('HK_Ember', (1., .22, .03), 9.)); BAM = P_('BambooDry', (.11, .072, .024), (.22, .15, .055), 12, .6)
# ---- 石台：一塊塊大石板 ----
PX, PY, PZ = 2.95, 2.45, .30
def slabs(x0, x1, y0, y1, z, th, sx, sy):
    y = y0
    while y < y1 - .05:
        d = min(sy * RG.uniform(.85, 1.15), y1 - y); d = y1 - y if y1 - y - d < .35 else d; x = x0
        while x < x1 - .05: w = min(sx * RG.uniform(.75, 1.25), x1 - x); w = x1 - x if x1 - x - w < .35 else w; stone(ST, (x + w / 2, y + d / 2, z - th / 2 + RG.uniform(-.004, .004)), (w * .992, d * .992, th), rough=.022, cut=.05); x += w
        y += d
slabs(-PX, PX, -PY, PY, PZ, .16, 1.15, .95)
for a, b in rect(PX - .16, PY - .16): course(ST, a, b, .09, .26, .30, .0, .55, 1.05, .05)
slabs(-.75, .95, -PY - .42, -PY, .15, .15, .9, .42)
# ---- 柱、樑、頂 ----
QX, QY, TOP = 2.35, 1.90, 2.98
for x in (-QX, QX):
    for y in (-QY, QY): stone(ST, (x, y, PZ + .09), (.46, .46, .22), rough=.03, cut=.08); beam(WOOD, (x, y, PZ + .17), (x, y, TOP), .235, .235, up=(0, 1, 0), wob=.010, ch=.020, tone=RG.uniform(.35, .7))
for y in (-QY, QY): beam(WOOD, (-QX - .45, y, TOP + .10), (QX + .45, y, TOP + .10), .19, .24, wob=.012)
for x in (-QX, QX): beam(WOOD, (x, -QY - .45, TOP + .24), (x, QY + .45, TOP + .24), .18, .21, wob=.012)
beam(WOOD, (-QX, 0, TOP + .22), (QX, 0, TOP + .22), .17, .20); beam(WOOD, (0, 0, TOP + .3), (0, 0, 4.55), .15, .15, up=(0, 1, 0))
for x in (-QX, QX):
    for y in (-QY, QY): sx, sy = -np.sign(x), -np.sign(y); beam(WOOD, (x, y, TOP - .52), (x + sx * .50, y, TOP + .02), .10, .10); beam(WOOD, (x, y, TOP - .52), (x, y + sy * .50, TOP + .14), .10, .10)
EX, EY, EZ, RX, RZ = QX + 1.10, QY + 1.10, 3.10, .72, 4.72; C = [(-EX, -EY, EZ), (EX, -EY, EZ), (EX, EY, EZ), (-EX, EY, EZ)]; T = [(-RX, 0, RZ), (RX, 0, RZ), (RX, 0, RZ), (-RX, 0, RZ)]
for i in range(4): f = slate_face(TILE, C[i], C[(i + 1) % 4], T[i], T[(i + 1) % 4], .10, .10, moss=.20, B=WOOD); rafters(WOOD, f, zdrop=.125, sp=.36, inn=3.2, w=.07, h=.09)
for i in range(4):       # 四條脊：一塊塊石板斜扣
    c, t = np.array(C[i], float), np.array(T[i], float); L = np.linalg.norm(t - c); n = int(L / .20); path = lambda x: c + (t - c) * x + Z * (-.10 * 4 * x * (1 - x) + .10 * max(0., 1 - x * 1.6))
    for k in range(n + 1):
        x = k / n; p, q = path(x), path(min(1.03, x + .06)); d = nrm(q - p); s = nrm(np.cross(d, Z)); up = np.cross(s, d); mo = .25 + .3 * RG.normal(); tn = RG.uniform(.2, .9)
        for sg in (-1, 1): sl = nrm(s * sg - Z * .42); hh = nrm(np.cross(d, sl) * sg); hh = hh if hh[2] > 0 else -hh; b0 = p + up * .055 - d * .03; V = [b0 + sl * a + d * b + hh * e for e in (.020, 0.) for a, b in ((0, 0), (.155, 0), (.155, .30), (0, .30))]; TILE.add(V, np.array([[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]), None, tn, mo=mo)
ridge(TILE, (-RX - .16, 0, RZ + .06), (RX + .16, 0, RZ + .06), .115, M=GREY, moss=.5)
# ---- 石砌茶桌、爐子、水壺 ----
tx, ty, tw, td, th = .10, -.15, 1.95, 1.0, .74
for r, (z, h) in enumerate(((.12, .25), (.365, .235), (.585, .20))):
    for a, b in rect(tw / 2 - .13, td / 2 - .13): course(ST, (a[0] + tx, a[1] + ty), (b[0] + tx, b[1] + ty), PZ + z, h * 1.0, .28, 0, .32 + .1 * (r % 2), .62, .05)
slabs(tx - tw / 2 - .13, tx + tw / 2 + .13, ty - td / 2 - .12, ty + td / 2 + .12, PZ + th + .035, .105, 1.12, 1.24); zt = PZ + th + .037
kx, ky = tx + .02, ty - .08
lathe(IRON, (kx, ky, zt), [(0, .0), (.17, 0), (.18, .02), (.165, .05), (.19, .09), (.235, .145), (.245, .20), (.222, .205), (.20, .16), (.0, .14)], 30); lathe(EMB, (kx, ky, zt + .150), [(.0, .02), (.12, .018), (.185, .0)], 24)
for k in range(9): a = k / 9 * 2 * math.pi; q = V3(kx + .215 * math.cos(a), ky + .215 * math.sin(a), zt + .118); EMB.add([q + V3(-math.sin(a), math.cos(a), 0) * s * .030 + Z * t + V3(math.cos(a), math.sin(a), 0) * (.007 + t * .5) for s, t in ((-1, -.012), (1, -.012), (1, .020), (-1, .020))], [[0, 1, 2, 3]])
kz = zt + .205; lathe(IRON, (kx, ky, kz), [(0, 0), (.13, 0), (.175, .035), (.205, .095), (.200, .150), (.160, .200), (.105, .225), (.100, .235), (.112, .240), (.100, .256), (.045, .275), (.018, .280), (.022, .300), (.016, .315), (0, .318)], 34)
P = [V3(kx + .165, ky, kz + .115), V3(kx + .235, ky, kz + .135), V3(kx + .275, ky, kz + .180), V3(kx + .315, ky, kz + .225)]
for i, (a, b) in enumerate(zip(P[:-1], P[1:])): pole(IRON, a, b, .034 - i * .006, .028 - i * .006, 12, 0, seg=1)
P = [V3(kx + .150 * math.cos(t), ky, kz + .185 + .235 * math.sin(t)) for t in np.linspace(-.05, math.pi + .05, 19)]
for a, b in zip(P[:-1], P[1:]): pole(IRON, a, b, .0125, sides=9, wob=0, seg=1)
def cup(A, c, r=.058, h=.075, tone=None): lathe(A, c, [(0, .004), (r * .55, 0), (r * .58, .008), (r * .86, h * .45), (r, h), (r * .93, h * 1.01), (r * .78, h * .45), (0, h * .18)], 24, tone, .006)
for x, y, r in ((-.52, -.22, .070), (.50, -.25, .062), (.70, -.10, .066), (-.72, .10, .062)): cup(CUP, (tx + x, ty + y, zt), r, r * 1.25)
cup(STRAW, (tx - .62, ty - .34, zt), .085, .10)
bench(WOOD, (-1.72, -.95, PZ), 1.55, .06, .47, .34); bench(WOOD, (1.68, .30, PZ), 1.55, -.05, .47, .34); bench(WOOD, (.1, 1.25, PZ), 1.75, .02, .47, .34)
# ---- 茶攤 ----
sx, sy, sw, sd, sh = 5.35, .10, 2.75, 1.15, .95
for x in (-1, 1): beam(WOOD, (sx + x * sw / 2, sy - sd / 2, -.05), (sx + x * sw / 2, sy - sd / 2, 1.98), .135, .135, up=(0, 1, 0), wob=.010); beam(WOOD, (sx + x * sw / 2, sy + sd / 2 + .15, -.05), (sx + x * sw / 2, sy + sd / 2 + .15, 2.38), .135, .135, up=(0, 1, 0), wob=.010)
def planks(a, b, z0, z1, w=.185):
    a, b = V3(*a, 0), V3(*b, 0); L = np.linalg.norm(b - a); u = (b - a) / L; n = np.cross(u, Z); m = max(1, round(L / w)); w = L / m
    for i in range(m): p = a + u * (i + .5) * w + n * RG.uniform(-.004, .008); beam(WOOD, p + Z * (z0 + RG.uniform(-.02, .01)), p + Z * (z1 + RG.uniform(-.008, .008)), w * .965, .032, up=tuple(n), wob=.004, ch=.006, tone=RG.uniform(.1, .95))
x0, x1, y0, y1 = sx - sw / 2, sx + sw / 2, sy - sd / 2 - .05, sy + sd / 2 + .15; planks((x0 + .06, y0), (x1 - .06, y0), .10, sh); planks((x1 + .03, y0 + .08), (x1 + .03, y1), .10, sh); planks((x0 - .03, y1), (x0 - .03, y0 + .08), .10, sh)
for a, b in (((x0 - .05, y0 - .03), (x1 + .05, y0 - .03)), ((x1 + .06, y0), (x1 + .06, y1)), ((x0 - .06, y1), (x0 - .06, y0))): beam(WOOD, (*a, .10), (*b, .10), .06, .14); beam(WOOD, (*a, sh - .07), (*b, sh - .07), .05, .09)
for i in range(4): y = y0 - .02 + i * .315; beam(WOOD, (x0 - .16, y + .10, sh + .03), (x1 + .16, y + .10, sh + .03), .305, .058, wob=.004, tone=RG.uniform(.4, .8))
beam(WOOD, (x0, y1 - .02, 1.30), (x1, y1 - .02, 1.30), .05, .34, tone=.2); beam(WOOD, (x0, y1 - .02, 2.30), (x1, y1 - .02, 2.30), .09, .11); beam(WOOD, (x0, sy - sd / 2, 1.94), (x1, sy - sd / 2, 1.94), .09, .11)
for x in (x0, sx, x1): beam(WOOD, (x, y1 + .1, 2.42), (x, sy - sd / 2 - .42, 1.93), .06, .07)
pole(BAM, (x0 - .30, y1 + .06, 2.47), (x1 + .30, y1 + .06, 2.47), .032, sides=9); pole(BAM, (x0 - .30, sy - sd / 2 - .44, 1.965), (x1 + .30, sy - sd / 2 - .44, 1.965), .026, sides=9)
a, b = 150, 40; V = []; W0 = sw + .52       # 紅布篷：順著骨架下垂，前緣一瓣瓣
for i in range(a):
    u = i / (a - 1); x = x0 - .26 + W0 * u
    for j in range(b):
        v = j / (b - 1); sc = .30 + .075 * abs(math.sin(math.pi * u * 9)); L1 = 1.92
        if v < .72: t = v / .72; y = y1 + .10 - (sd + .72) * t; z = 2.515 - .515 * t - .050 * math.sin(math.pi * t) * (.6 + .4 * abs(math.sin(math.pi * u * 2))) + .010 * noise.noise(Vector((u * 16, t * 3, 2)))
        else: t = (v - .72) / .28; y = y1 + .10 - (sd + .72) - .030 - .020 * math.sin(u * 70) * t - .04 * t * noise.noise(Vector((u * 9, t, 7))); z = 2.0 - sc * t
        V.append((x + .01 * math.sin(v * 9), y, z))
AWN.add(V, grid_f(a, b), None, np.repeat((np.arange(a) * 9 // a % 2) * .55 + .25, b))
for ux, sg in ((x0 - .26, -1), (x1 + .26, 1)):       # 兩側垂邊
    V = []
    for i in range(40):
        t = i / 39
        for j in range(8): q = j / 7; V.append((ux + sg * .012 * math.sin(t * 25) * q, y1 + .10 - (sd + .72) * t, 2.515 - .515 * t - .050 * math.sin(math.pi * t) * .6 - q * (.17 + .06 * abs(math.sin(math.pi * t * 4)))))
    AWN.add(V, grid_f(40, 8), None, .35)
zc = sh + .06
jar(POT, (sx + .62, sy + .02, zc), 1.02, 1.12, .75); jar(POT, (sx + 1.02, sy + .30, zc), 1.08, 1.12, .45)
def bowl(A, c, r, h, tone=.5): lathe(A, c, [(0, 0), (r * .55, 0), (r * .80, h * .35), (r, h), (r * .95, h * 1.01), (r * .72, h * .4), (0, h * .25)], 30, tone, .01)
bowl(STRAW, (sx - .55, sy - .18, zc), .30, .15); r_ = RG.uniform
for k in range(520):       # 一籃茶菁：一片片葉子
    a, r = r_(0, 6.28), .27 * math.sqrt(r_(0, 1)); c = V3(sx - .55 + r * math.cos(a), sy - .18 + r * math.sin(a), zc + .115 + .10 * (1 - (r / .28) ** 2) + r_(-.008, .012)); d = nrm(V3(r_(-1, 1), r_(-1, 1), r_(-.25, .6))); s = nrm(np.cross(d, V3(r_(-.3, .3), r_(-.3, .3), 1))); L, w = r_(.035, .060), r_(.008, .014); LEAF.add([c, c + d * L * .5 + s * w, c + d * L, c + d * L * .5 - s * w], [[0, 1, 2, 3]])
cup(POT, (sx - 1.05, sy - .12, zc), .12, .19, .5); cup(CUP, (sx - .05, sy - .22, zc), .085, .10); cup(CUP, (sx + .22, sy - .20, zc), .088, .10); cup(CUP, (sx + .22, sy - .20, zc + .055), .088, .10); bowl(CUP, (sx + .22, sy - .20, zc), .06, .04)
px, py = x1 + .22, sy - .25; pole(WOOD, (px, py, -.1), (px, py, 3.55), .055, .045, 12, .012, tone=.7); pole(BAM, (px - .18, py - .03, 3.36), (px + 1.12, py - .03, 3.38), .022, .018, 9); banner(FLAG, (px + .56, py - .04, 3.35), (1, 0, 0), .92, 1.22, fold=.035, seed=3.)
C = finish([(TILE, 38), (WOOD, 32), (ST, 50), (GREY, None), (IRON, 40), (CUP, 50), (POT, 60), (STRAW, 50), (LEAF, None), (AWN, 60), (FLAG, None), (EMB, None), (BAM, 50)], 'A2_TEA')
ld = bpy.data.lights.new('TEA_Ember', 'POINT'); ld.energy = 3; ld.color = (1, .42, .12); ld.shadow_soft_size = .08; lo = bpy.data.objects.new('TEA_Ember', ld); lo.location = (kx, ky - .30, zt + .12); C.objects.link(lo)
bpy.ops.wm.save_as_mainfile(filepath=HD + 'A2_TEA.blend')
if 'shot' in sys.argv: studio([('tea_front', (-1.7, -14.2, 1.75), (2.35, 0, 2.05), 38, (1400, 710)), ('tea_near', (-2.6, -5.6, 1.75), (.2, 0, 1.35), 28, (1240, 790)), ('tea_side', (4.3, -5.3, 1.7), (5.2, 0, 1.45), 28, (1240, 790))])
