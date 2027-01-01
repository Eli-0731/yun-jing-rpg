# A2 ⑦ 溪邊：石階走下水、洗衣石板、踏石、搗衣木槌、木盆。原點在岸邊路的盡頭，朝 +y 往水裡走（z=0 岸上地面，水面約 -1.1）
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
import hk
AD = 'D:/chengtian/4-素材與快取/a2-plan/adds/'; WL = -1.10; ST = Acc('WASH_Stone', mat_slab()); WD = Acc('WASH_Wood', mat_wood()); SR = Acc('WASH_Straw', mat_plain('HK_Straw', (.13, .078, .024), (.23, .145, .050), 30, .85)); CL = Acc('WASH_Cloth', mat_plain('WS_Cloth', (.20, .185, .15), (.32, .30, .25), 4, .95, .4, .003)); CB = Acc('WASH_Cloth2', mat_plain('WS_Cloth2', (.030, .055, .10), (.060, .095, .16), 4, .95, .4, .003)); R = RG.uniform
n = 6       # 石階：每級兩三塊
for i in range(n):
    y, z = i * .40, -.04 - i * (abs(WL) - .06) / (n - 1); x = -1.05 + R(-.1, .1)
    while x < .95: w = min(R(.55, 1.15), 1.15 - x); stone(ST, (x + w / 2, y + .25 + R(-.03, .03), z - .13 + R(-.012, .012)), (w * .98, .56, .27), rot=R(-.04, .04), rough=.05); x += max(w, .4)
for sg in (-1, 1):
    for i in range(6): stone(ST, (sg * R(1.32, 1.5), .05 + i * .42, -.20 - i * .20), (R(.36, .58), R(.38, .52), R(.30, .42)), rot=R(0, 3), rough=.13)       # 階邊護石
for x, y, w, d, r in ((-2.2, 2.78, 1.55, .85, .06), (-.35, 3.03, 1.75, .95, -.05), (1.65, 2.85, 1.45, .85, .10), (3.3, 2.58, 1.25, .80, -.12)): stone(ST, (x, y, WL + .03), (w, d, .30), rot=r, rough=.035, cut=.09); [stone(ST, (x + R(-.5, .5), y + R(-.2, .35), WL - .32), (R(.5, .8), R(.4, .6), .45), rot=R(0, 3), rough=.12) for _ in range(2)]       # 洗衣石板：微露水面
for k in range(7): stone(ST, (-3.4 - k * .82 + R(-.08, .08), 2.83 + .28 * math.sin(k * 1.1), WL + .02 + R(-.02, .03)), (R(.55, .78), R(.48, .66), .30), rot=R(0, 3), rough=.09)       # 沿岸踏石
c = V3(-.75, 2.93, WL + .185); m = 22       # 木盆、衣服、搗衣槌
for i in range(m):
    a0, a1 = i / m * 6.2832, (i + .95) / m * 6.2832; V, U = [], []
    for r, z in ((0, .02), (.21, .02), (.215, 0), (.245, .10), (.27, .20), (.25, .205), (.23, .10), (0, .06)):
        for a in np.linspace(a0, a1, 4): V.append(c + V3(r * math.cos(a), r * math.sin(a), z)); U.append((a * .3 + i, z))
    WD.add(V, grid_f(8, 4)[:, ::-1], U, R(.2, .9))
lathe(SR, c + Z * .11, [(.243, 0), (.258, .004), (.259, .02), (.248, .026)], 36, .3)
def heap(A, c, r, h, sd): V = [V3(*c) + V3(r * t * math.cos(a), r * t * math.sin(a), h * (1 - t ** 2.2) + .035 * noise.noise(Vector((math.cos(a) * t * 3 + sd, math.sin(a) * t * 3, sd))) * (1 - t * .5) + .018 * math.sin(a * 6 + t * 9 + sd)) for t in np.linspace(0, 1, 14) for a in np.linspace(0, 6.2832, 41)]; A.add(V, grid_f(14, 41), None, .5)
heap(CL, c + Z * .12, .235, .11, 2); heap(CB, (.35, 3.05, WL + .18), .27, .07, 5); heap(CL, (1.75, 2.88, WL + .18), .22, .05, 9); pole(WD, (.02, 2.78, WL + .205), (.42, 2.71, WL + .215), .034, .030, 10, .003, tone=.7); pole(WD, (.42, 2.71, WL + .215), (.60, 2.68, WL + .216), .015, .017, 8, .002, tone=.7)
basket(SR, (1.95, -.15, .02), .26, .30, .55)
C = finish([(ST, 50), (WD, 40), (SR, 50), (CL, None), (CB, None)], 'A2_WASH'); bpy.ops.wm.save_as_mainfile(filepath=AD + 'A2_WASH.blend')
if 'shot' in sys.argv: hk.HD = AD; [setattr(o, 'location', (0, 0, 1.4)) for o in C.objects]; hk.studio([('wash_a', (-5.2, -2.2, 3.6), (0, 2.4, .3), 30, (1240, 620))])
