# 12/07 v3（v2 備份 camphor_leafcard_tex_v2_bak1207.py：太灰、疊葉黏成一團）GT02 遊戲版葉片卡貼圖：自然的一小叢樟樹葉。
#   v1（camphor_leafcard_tex_bak1207.py）是魚骨狀：左右交替、同角度、等間距 → 樹冠上看起來排得很生硬。
#   v2：小枝彎曲並分叉；葉子在每根枝上螺旋互生、往枝端聚集；角度、大小、彎度都不同；
#       部分葉子側著看（變窄）；葉面由中脈往邊緣、由基部往尖端有漸層，不是硬切兩色。
#   灰階（遊戲裡乘上 LeafColour 頂點色），alpha 去背。卡長邊＝枝條方向（UV v 0→1 = 枝基→枝端）。
#   python camphor_leafcard_tex.py → GT02_out/Textures/GT02_LeafCard_<n>.png
import math, random
from PIL import Image, ImageDraw, ImageFilter

OUT = 'D:/chengtian/4-素材與快取/bark-sample/GT02_out/Textures/'
SS = 4
W, H = 512, 1024
M = 6  # 邊界留白（像素）


def bez(p0, p1, p2, t):
    a = (1 - t) ** 2; b = 2 * (1 - t) * t; c = t * t
    return (a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1])


def branch_pts(p0, ang, length, bend, n=14):
    """彎曲小枝：二次曲線，bend = 中點往側邊偏移比例"""
    ca, sa = math.cos(ang), math.sin(ang)
    p2 = (p0[0] + length * ca, p0[1] + length * sa)
    mid = (p0[0] + .5 * length * ca - bend * length * sa, p0[1] + .5 * length * sa + bend * length * ca)
    return [bez(p0, mid, p2, k / n) for k in range(n + 1)]


def leaf_geom(bx, by, ang, L, Wd, curl, n=22):
    """卵形葉，中脈彎曲（curl），回傳 中脈點、左緣、右緣"""
    ca, sa = math.cos(ang), math.sin(ang)
    mid, left, right = [], [], []
    for i in range(n + 1):
        t = i / n
        if t < .36:
            w = Wd / 2 * math.sin(math.pi / 2 * (t / .36)) ** .75
        else:
            w = Wd / 2 * math.cos(math.pi / 2 * (t - .36) / .64) ** 1.4
        x = t * L; y = curl * L * t * t                     # 中脈往一側彎
        dy = 2 * curl * L * t; nl = math.hypot(L, dy) or 1   # 法線
        nx, ny = -dy / nl, L / nl
        pts = []
        for side in (0, 1, -1):
            px, py = x + side * w * nx, y + side * w * ny
            pts.append((bx + px * ca - py * sa, by + px * sa + py * ca))
        mid.append(pts[0]); left.append(pts[1]); right.append(pts[2])
    return mid, left, right


def inside(pts, S):
    return all(M * S < x < (W - M) * S and M * S < y < (H - M) * S for x, y in pts)


def draw_card(seed, name, n_br, leaf_frac, per_br):
    rnd = random.Random(seed)
    S = SS
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # 主枝：從底部中間往上、略彎
    main = branch_pts((W * S * rnd.uniform(.44, .56), H * S * .995), -math.pi / 2 + rnd.uniform(-.08, .08),
                      H * S * .9, rnd.uniform(-.12, .12))
    branches = [(main, 7.0)]
    for b in range(n_br):                                     # 側枝，從主枝中上段分出，往左右斜上
        k = int(len(main) * rnd.uniform(.25, .7)); p0 = main[k]
        side = 1 if b % 2 == 0 else -1
        ang = -math.pi / 2 + side * rnd.uniform(.45, .85)
        branches.append((branch_pts(p0, ang, H * S * rnd.uniform(.32, .48), -side * rnd.uniform(.05, .15)), 4.5))
    leaves = []
    for bi, (pts, wid) in enumerate(branches):
        nleaf = per_br + (2 if bi == 0 else 0)
        phase = rnd.random() * math.tau
        for i in range(nleaf):
            # 往枝端聚集：t 偏向 1
            t = .12 + .88 * (1 - (1 - (i + rnd.uniform(.1, .9)) / nleaf) ** 1.4)
            k = min(len(pts) - 2, int(t * (len(pts) - 1)))
            bx, by = pts[k]; tx, ty = pts[k + 1][0] - bx, pts[k + 1][1] - by
            br_ang = math.atan2(ty, tx)
            # 螺旋互生：每片繞枝轉 ~137°，投影到平面＝左右偏角大小不一，有的幾乎正對/背對鏡頭
            phi = phase + i * 2.4
            spread = math.sin(phi)                             # -1..1 左右
            face = abs(math.cos(phi))                          # 1=正對（葉寬）0=側看（窄）
            ang = br_ang + spread * rnd.uniform(.5, 1.15) + rnd.uniform(-.15, .15)
            L = H * S * leaf_frac * rnd.uniform(.75, 1.12) * (1 - .25 * t * (bi == 0))
            Wd = L * rnd.uniform(.40, .50) * (.45 + .55 * (1 - face * .8))
            curl = rnd.uniform(-.12, .12) + .1 * spread
            for _ in range(14):
                mid, lf, rt = leaf_geom(bx, by, ang, L, Wd, curl, 12)
                if inside(lf + rt + mid, S): break
                L *= .9; Wd *= .9
            leaves.append((rnd.random() + (.6 if face < .4 else 0), bx, by, ang, L, Wd, curl, rnd.random()))
    for pts, wid in branches:
        d.line(pts, fill=(92, 86, 76, 255), width=int(wid * S), joint='curve')
    for _, bx, by, ang, L, Wd, curl, r in sorted(leaves):
        mid, lf, rt = leaf_geom(bx, by, ang, L, Wd, curl)
        base = .90 + .10 * r                                   # 每片亮度不同（v3 差距加大）
        lit_left = r > .5                                      # 光從哪側來
        n = len(mid) - 1
        for i in range(n):                                     # 一條條小四邊形 → 漸層
            t = i / n
            along = .96 + .06 * t                               # 尖端略亮
            for edge, is_left in ((lf, True), (rt, False)):
                lit = is_left == lit_left
                g = base * along * (1.0 if lit else .91)
                # 中脈→邊緣：靠中脈稍暗、邊緣亮（摺面），用兩段
                inner = [(mid[i][0], mid[i][1]), ((mid[i][0] + edge[i][0]) / 2, (mid[i][1] + edge[i][1]) / 2),
                         ((mid[i + 1][0] + edge[i + 1][0]) / 2, (mid[i + 1][1] + edge[i + 1][1]) / 2), (mid[i + 1][0], mid[i + 1][1])]
                outer = [inner[1], (edge[i][0], edge[i][1]), (edge[i + 1][0], edge[i + 1][1]), inner[2]]
                gi = int(min(255, 255 * g * .93)); go = int(min(255, 255 * g))   # v3 調亮
                d.polygon(inner, fill=(gi, gi, gi, 255)); d.polygon(outer, fill=(go, go, go, 255))
        # v3：葉緣細暗邊，疊在一起的葉子才分得開
        d.line(lf + rt[::-1] + [lf[0]], fill=(int(150 * base),) * 3 + (255,), width=int(1.3 * S), joint='curve')
        # 中脈：細、比葉面淺一點
        d.line(mid[:-2], fill=(int(222 * base),) * 3 + (255,), width=int(1.6 * S))
        for sd, e in ((1, lf), (-1, rt)):                     # 離基三出脈（淡）
            j0, j1 = int(n * .08), int(n * .62)
            p0 = mid[j0]; p1 = ((mid[j1][0] * .6 + e[j1][0] * .4), (mid[j1][1] * .6 + e[j1][1] * .4))
            pm = ((mid[int(n * .35)][0] * .45 + e[int(n * .35)][0] * .55), (mid[int(n * .35)][1] * .45 + e[int(n * .35)][1] * .55))
            d.line([p0, pm, p1], fill=(int(215 * base),) * 3 + (255,), width=int(1.0 * S))
        ca, sa = math.cos(ang), math.sin(ang)
        d.line([(bx - 7 * S * ca, by - 7 * S * sa), (bx, by)], fill=(120, 112, 92, 255), width=int(2.4 * S))   # 葉柄
    im = im.resize((W, H), Image.LANCZOS)
    rgb = im.convert('RGB'); a = im.split()[3]
    bg = rgb.filter(ImageFilter.GaussianBlur(6))
    out = Image.composite(rgb, bg, a.point(lambda v: 255 if v > 8 else 0)); out.putalpha(a)
    out.save(OUT + f'GT02_LeafCard_{name}.png'); print('SAVED', name, len(leaves), 'leaves')


draw_card(11, 'near', 2, .38, 4)    # v4：葉子跟高模一樣大（卡長≈2.4 片葉），約 8 片
draw_card(23, 'far', 3, .29, 5)     # LOD1/2：卡較大，約 14 片
