# A2 路邊小客棧（照設計圖 I1）：兩層、四坡黑瓦頂、一圈腰簷、剝落灰泥、酒旗、側棚木盆。正面朝 -y，原點在地面中央
#   python bl.py <log> -b --factory-startup -P ../a2-plan/houses/inn.py -- [shot]
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
WALL = Acc('INN_Wall', mat_wall()); TILE = Acc('INN_Tile', mat_tile()); WOOD = Acc('INN_Wood', mat_wood()); ST = Acc('INN_Stone', mat_stone()); DARK = Acc('INN_Dark', mat_plain('HK_Dark', (.012, .009, .006), (.022, .016, .010)))
POT = Acc('INN_Pot', mat_plain('HK_Pot', (.070, .026, .011), (.170, .070, .028), 7, .38, .25, .004)); STRAW = Acc('INN_Straw', mat_plain('HK_Straw', (.13, .078, .024), (.23, .145, .050), 30, .85)); GREY = Acc('INN_Mortar', mat_plain('HK_Mortar', (.10, .088, .070), (.19, .165, .13), 9, .95)); FLAG = Acc('INN_Flag', mat_cloth('HK_FlagJar', HD + 'flag_jar.png')); ROPE = Acc('INN_Rope', mat_plain('HK_Rope', (.30, .20, .10), (.44, .32, .17), 60, .95))
BX, BY, UX, UY, Z0 = 3.8, 2.9, 3.45, 2.55, .30
# ---- 牆 ----
wl, wr, wu, wur = (-2.35, 1.75, 1.0, 1.1), (2.50, 1.75, 1.05, 1.1), (-.35, 4.86, 1.40, 1.05), (.15, 4.86, .72, .95); DX0, DX1, DZ = -.44, 1.12, 2.62      # 窗 (x, z, w, h)
hole = lambda q, off, z0: (q[0] - q[2] / 2 + off, q[0] + q[2] / 2 + off, q[1] - q[3] / 2 - z0, q[1] + q[3] / 2 - z0)
wall(WALL, (-BX, -BY, Z0), (1, 0, 0), BX * 2, 2.9, [hole(wl, BX, Z0), hole(wr, BX, Z0), (DX0 + BX, DX1 + BX, -1, DZ - Z0)], 1, .44); wall(WALL, (BX, -BY, Z0), (0, 1, 0), BY * 2, 2.9, [], 2, .44); wall(WALL, (BX, BY, Z0), (-1, 0, 0), BX * 2, 2.9, [], 3, .36, .03); wall(WALL, (-BX, BY, Z0), (0, -1, 0), BY * 2, 2.9, [], 4, .40)
U0 = 3.45; wall(WALL, (-UX, -UY, U0), (1, 0, 0), UX * 2, 2.45, [hole(wu, UX, U0)], 5, .38, low=.10); wall(WALL, (UX, -UY, U0), (0, 1, 0), UY * 2, 2.45, [hole(wur, UY, U0)], 6, .40, low=.10); wall(WALL, (UX, UY, U0), (-1, 0, 0), UX * 2, 2.45, [], 7, .34, .03, low=.10); wall(WALL, (-UX, UY, U0), (0, -1, 0), UY * 2, 2.45, [], 8, .38, low=.10)
# ---- 木構 ----
for x in (-BX, BX):
    for y in (-BY, BY): beam(WOOD, (x, y, Z0 - .02), (x, y, 3.22), .27, .27, up=(0, 1, 0), wob=.012, ch=.022)
for x in (DX0 - .12, DX1 + .12): beam(WOOD, (x, -BY - .02, Z0), (x, -BY - .02, 3.12), .23, .22, up=(0, 1, 0), wob=.010, ch=.018)
beam(WOOD, (DX0 - .3, -BY - .05, DZ + .08), (DX1 + .3, -BY - .05, DZ + .08), .16, .20, wob=.008); beam(WOOD, (DX0, -BY - .02, Z0 + .04), (DX1, -BY - .02, Z0 + .04), .20, .10)       # 門楣、門檻
for x in (-UX, UX):
    for y in (-UY, UY): beam(WOOD, (x, y, 3.55), (x, y, 5.86), .23, .23, up=(0, 1, 0), wob=.010, ch=.018)
beam(WOOD, (2.35, -UY - .015, 3.72), (2.35, -UY - .015, 5.8), .17, .13, up=(0, 1, 0))
for a, b in (((-UX, -UY), (UX, -UY)), ((UX, -UY), (UX, UY)), ((UX, UY), (-UX, UY)), ((-UX, UY), (-UX, -UY))):
    n = nrm(np.cross(V3(b[0] - a[0], b[1] - a[1], 0), Z)) * .03
    for z, h in ((3.86, .15), (5.70, .19)): beam(WOOD, V3(*a, z) + n, V3(*b, z) + n, .15, h, wob=.010)
window(WOOD, DARK, (wl[0], -BY, wl[1]), (1, 0, 0), wl[2], wl[3]); window(WOOD, DARK, (wr[0], -BY, wr[1]), (1, 0, 0), wr[2], wr[3]); window(WOOD, DARK, (wu[0], -UY, wu[1]), (1, 0, 0), wu[2], wu[3], nx=6); window(WOOD, DARK, (UX, wur[0], wur[1]), (0, 1, 0), wur[2], wur[3], nx=6, double=False)
# ---- 屋頂 ----
def hip(ex, ey, ez, rx, ry, rz, sag, lift, moss, inn, B=True, up_z=.0):
    C = [(-ex, -ey, ez), (ex, -ey, ez), (ex, ey, ez), (-ex, ey, ez)]; T = [(-rx, -ry, rz), (rx, -ry, rz), (rx, ry, rz), (-rx, ry, rz)]
    for i in range(4): j = (i + 1) % 4; f = roof_face(TILE, C[i], C[j], T[i], T[j], sag, lift, moss=moss, B=WOOD); rafters(WOOD, f, inn=inn)
    for i in range(4): c, t = np.array(C[i], float), np.array(T[i], float); d = nrm(t - c); ridge(TILE, c - d * .04 + Z * .045, t + Z * .05, .125, M=GREY, moss=moss, sag=sag, lift=lift)
hip(UX + .86, UY + .86, 5.74, 1.45, 0, 8.02, .10, .13, .50, 1.35); ridge(TILE, (-1.62, 0, 8.09), (1.62, 0, 8.09), .135, M=GREY, moss=.45)
hip(BX + .92, BY + .92, 2.98, UX + .02, UY + .02, 3.74, .035, .07, .66, 1.05)
# ---- 右側棚 ----
f = roof_face(TILE, (6.55, -2.2, 2.20), (6.55, 2.95, 2.20), (4.55, -2.2, 2.93), (4.55, 2.95, 2.93), .03, .0, moss=.7, B=WOOD); rafters(WOOD, f, inn=2.1); ridge(TILE, (6.60, -2.2, 2.24), (4.55, -2.2, 2.98), .105, M=GREY, moss=.6)
for y in (-2.05, 2.8): beam(WOOD, (6.22, y, 0), (6.22, y, 2.30), .17, .17, up=(0, 1, 0), wob=.012); beam(WOOD, (3.85, y, 2.52), (6.4, y, 2.18), .13, .15)
beam(WOOD, (6.22, -2.3, 2.24), (6.22, 3.0, 2.24), .14, .15); beam(WOOD, (6.22, -2.0, 1.55), (5.55, -2.05, 2.24), .09, .08)
for z in (.42, 1.30): beam(WOOD, (3.9, 2.8, z), (6.22, 2.8, z), .08, .10)
for i in range(9): x = 4.05 + i * .245; beam(WOOD, (x, 2.8, .30), (x, 2.8, 2.0), .045, .035, up=(0, 1, 0), wob=.004)
c = V3(5.05, -.9, .50); prof = [(.0, .05), (.52, .05), (.56, .0), (.62, .22), (.70, .50), (.665, .52), (.60, .25), (.0, .22)]; n = 26       # 大木盆：一片片桶板＋竹箍
for i in range(n):
    a0, a1 = i / n * 2 * math.pi, (i + .955) / n * 2 * math.pi; V, U = [], []; tn = RG.uniform(.2, .9)
    for r, z in prof:
        for a in np.linspace(a0, a1, 4): V.append(c + V3(r * math.cos(a), r * math.sin(a), z)); U.append((a * .6 + i, z))
    WOOD.add(V, grid_f(len(prof), 4)[:, ::-1], U, tn)
for z, r in ((.13, .598), (.38, .672)): lathe(STRAW, c + Z * z, [(r - .01, 0), (r + .016, .006), (r + .018, .03), (r - .01, .04)], 40, .25)
for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): beam(WOOD, c + V3(sx * .44, sy * .40, .02), c + V3(sx * .52, sy * .46, -.50), .09, .08)
for sy in (-1, 1): beam(WOOD, c + V3(-.62, sy * .38, .0), c + V3(.62, sy * .38, .0), .08, .08)
for k in range(6):       # 牆上一捲麻繩
    r = .17 + .012 * k; p0 = V3(BX + .10 + .012 * (k % 3), -1.35, 1.82); P = [p0 + V3(.01 * math.sin(k + t), r * .72 * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 19)]
    for a, b in zip(P[:-1], P[1:]): pole(ROPE, a, b, .012, sides=6, wob=0, seg=1)
beam(WOOD, (BX, -1.35, 2.02), (BX + .20, -1.35, 2.05), .035, .035)
# ---- 門裡：架子和陶罐 ----
YB = -1.15; DARK.add([(-1.2, YB, .2), (2.0, YB, .2), (2.0, YB, 3.1), (-1.2, YB, 3.1)], [[0, 1, 2, 3]]); DARK.add([(-1.2, -BY, .31), (2.0, -BY, .31), (2.0, YB, .31), (-1.2, YB, .31)], [[0, 1, 2, 3]])
for x in (-1.2, 2.0): DARK.add([(x, -BY + .05, .2), (x, YB, .2), (x, YB, 3.1), (x, -BY + .05, 3.1)], [[0, 1, 2, 3]])
for z in (1.18, 1.72, 2.26): beam(WOOD, (-.9, YB - .28, z), (1.7, YB - .28, z), .46, .045, tone=.35)
for x in (-.55, .35, 1.25): beam(WOOD, (x, YB - .08, .3), (x, YB - .08, 2.9), .07, .07, up=(0, 1, 0), tone=.3)
for z, s0, s1, sp in ((.32, 1.35, 1.75, .56), (1.21, .72, .92, .34), (1.75, .74, .95, .36), (2.29, .70, .95, .38)):
    x = -.75
    while x < 1.55: s = RG.uniform(s0, s1); jar(POT, (x + RG.uniform(-.03, .03), YB - .32 + RG.uniform(-.05, .05) - (.25 if z < 1 else 0), z), s, RG.uniform(.9, 1.15), L=STRAW if RG.uniform() < .35 else None); x += sp * RG.uniform(.9, 1.15)
# ---- 石台基、台階 ----
def course(a, b, z, h, d, out, lo=.42, hi=.86):
    a, b = V3(*a), V3(*b); L = np.linalg.norm(b - a); u = (b - a) / L; n = np.cross(np.append(u, 0), Z)[:2]; x = 0
    while x < L - .08: l = min(RG.uniform(lo, hi), L - x); l = L - x if L - x - l < .22 else l; p = a + u * (x + l / 2) + n * (out + RG.uniform(-.02, .02)); stone(ST, (*p, z + RG.uniform(-.012, .012)), (l * .985, d, h), rot=math.atan2(u[1], u[0]) + RG.uniform(-.02, .02), rough=.085); x += l
E = .10
for a, b in (((-BX - E, -BY - E), (BX + E, -BY - E)), ((BX + E, -BY - E), (BX + E, BY + E)), ((BX + E, BY + E), (-BX - E, BY + E)), ((-BX - E, BY + E), (-BX - E, -BY - E))): course(a, b, .15, .34, .46, .10)
stone(ST, (.34, -3.62, .125), (1.15, .56, .20), rough=.05); stone(ST, (1.22, -3.60, .115), (.62, .54, .19), rough=.06); stone(ST, (-.42, -3.62, .12), (.55, .52, .19), rough=.06); stone(ST, (.05, -4.10, .045), (1.2, .52, .15), rough=.05); stone(ST, (1.05, -4.08, .04), (.82, .5, .14), rough=.06)
for k in range(9): a = RG.uniform(-1.6, 2.2); stone(ST, (a, -4.75 - RG.uniform(0, 1.5), .0), (RG.uniform(.35, .75), RG.uniform(.3, .55), .07), rot=RG.uniform(0, 3), rough=.05)
# ---- 前面：長凳、籃子、酒旗 ----
bench(WOOD, (-2.72, -3.62, 0), 2.0, .02, .50, .36); basket(STRAW, (-2.25, -3.60, .54), .215, .36, .5); lathe(STRAW, (-2.25, -3.60, .89), [(.225, 0), (.20, .05), (.10, .085), (.03, .09), (.03, .12), (0, .125)], 26, .5)
px, py = 2.15, -4.7; pole(WOOD, (px, py, -.1), (px, py, 5.15), .098, .085, 14, .012, tone=.75); pole(WOOD, (px - .55, py - .04, 4.62), (px + 1.95, py - .04, 4.66), .036, .030, 9, .008, tone=.6); banner(FLAG, (px + 1.03, py - .05, 4.60), (1, 0, 0), 1.24, 1.68)
for x in (px + .45, px + 1.05, px + 1.6): lathe(ROPE, (x, py - .04, 4.60), [(.045, 0), (.052, .02), (.045, .07)], 12)
C = finish([(WALL, None), (TILE, 38), (WOOD, 32), (ST, 50), (DARK, None), (GREY, None), (POT, 60), (STRAW, 50), (FLAG, None), (ROPE, None)], 'A2_INN')
ld = bpy.data.lights.new('INN_Lamp', 'POINT'); ld.energy = 26; ld.color = (1, .60, .28); ld.shadow_soft_size = .18; lo = bpy.data.objects.new('INN_Lamp', ld); lo.location = (.4, -2.15, 2.55); C.objects.link(lo)
bpy.ops.wm.save_as_mainfile(filepath=HD + 'A2_INN.blend')
if 'shot' in sys.argv: studio([('inn_front', (6.6, -18.5, 1.9), (.75, 0, 3.55), 47, (1240, 790)), ('inn_near', (-3.6, -9.2, 1.65), (.3, -2, 2.3), 30, (1240, 790)), ('inn_side', (15.5, -8.5, 3.2), (1.5, 0, 3.2), 42, (1240, 790))])
