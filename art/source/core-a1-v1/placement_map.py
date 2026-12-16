# 青溪村房子落點總圖（12/01）：每棟房子的位置、大小、正面朝向（紅邊＋箭頭）、離路多遠、正面跟路平不平行
#   python placement_map.py [in=plan|new]  → placement/A1_落點總圖.png ＋ placement/A1_落點表.txt
import math, sys, json
from PIL import Image, ImageDraw, ImageFont
src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
a = src.index('# ---------------- 平面配置'); b = src.index('# ---------------- 地形')
g = {'math': math}; exec(src[a:b], g)
HOUSES = g['HOUSES']
new = 'new' in sys.argv
if new:
    HOUSES = [tuple(h) for h in json.load(open('D:/chengtian/4-素材與快取/a1-scene/placement/houses_final.json', encoding='utf-8'))['houses']]
ROADS = {'主路': g['ROAD_MAIN'], '民居巷': g['LANE_HOME'], '往溪小路': g['PATH_WEST'], '往演武場': g['PATH_EAST'], '往北': g['PATH_NORTH'], '往藥田': g['PATH_HERB']}
S = 9; X0, Y0, X1, Y1 = -95, -135, 75, 70
Wd, Hd = int((X1 - X0) * S), int((Y1 - Y0) * S)
im = Image.new('RGB', (Wd, Hd + 120), (236, 230, 214)); d = ImageDraw.Draw(im)
F = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 22); FS = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 17); FB = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 34)
P = lambda x, y: ((x - X0) * S, (Y1 - y) * S)
for k in range(-90, 80, 10):
    d.line([P(k, Y0), P(k, Y1)], fill=(222, 214, 196)); d.line([P(X0, k), P(X1, k)], fill=(222, 214, 196)) if Y0 <= k <= Y1 else None
# 溪、渠
d.line([P(*p) for p in g['CREEK']], fill=(120, 170, 200), width=int(9 * S)); d.line([P(*p) for p in g['CHANNEL']], fill=(140, 185, 210), width=int(1.6 * S))
# 廣場、藥田、演武場
cx, cy = P(*g['PLAZA_C']); r = g['PLAZA_R'] * S; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(214, 204, 182), outline=(150, 140, 120), width=3)
r2 = 7.5 * S; d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=(90, 120, 60), width=4); d.text((cx - 40, cy - 12), '老樟樹', font=F, fill=(60, 90, 40))
hx, hy, hw, hd = g['HERB']; d.rectangle([P(hx - hw / 2, hy + hd / 2), P(hx + hw / 2, hy - hd / 2)], fill=(200, 215, 170), outline=(120, 150, 90)); d.text(P(hx - 4, hy + 1), '藥田', font=F, fill=(70, 100, 50))
yx, yy = P(*g['YARD_C']); r3 = g['YARD_R'] * S; d.ellipse([yx - r3, yy - r3, yx + r3, yy + r3], outline=(150, 120, 90), width=3); d.text((yx - 36, yy - 12), '演武場', font=F, fill=(110, 80, 50))
for name, pts in ROADS.items():
    w_ = 4.0 if name in ('主路',) else 2.6
    d.line([P(*p) for p in pts], fill=(196, 176, 140), width=int(w_ * S), joint='curve')
    d.text(P(*pts[len(pts) // 2]), name, font=FS, fill=(120, 95, 60))
if new:
    for fp in json.load(open('D:/chengtian/4-素材與快取/a1-scene/placement/houses_final.json', encoding='utf-8'))['footpaths']:
        d.line([P(*q) for q in fp], fill=(205, 186, 150), width=int(1.6 * S), joint='curve')
bx, by = P(*g['BRIDGE']); d.rectangle([bx - 22, by - 10, bx + 22, by + 10], fill=(150, 150, 150)); d.text((bx - 20, by + 12), '石拱橋', font=FS, fill=(60, 60, 60))
ax_, ay_ = P(*g['ALCH']); d.rectangle([ax_ - 30, ay_ - 25, ax_ + 30, ay_ + 25], outline=(140, 60, 60), width=3); d.text((ax_ - 30, ay_ + 28), '煉丹房', font=FS, fill=(140, 60, 60))


def seg_near(x, y):
    best = None
    for name, pts in ROADS.items():
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            dx, dy = bx - ax, by - ay; t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            px, py = ax + t * dx, ay + t * dy; dist = math.hypot(x - px, y - py)
            if best is None or dist < best[0]:
                best = (dist, name, (px, py), math.atan2(dy, dx))
    pd = math.hypot(x - g['PLAZA_C'][0], y - g['PLAZA_C'][1]) - g['PLAZA_R']
    if pd < best[0]:
        best = (pd, '廣場', g['PLAZA_C'], None)
    return best


rows = []
TIER = json.load(open('D:/chengtian/4-素材與快取/a1-scene/placement/tiers.json', encoding='utf-8')) if new else {}
for i, (x, y, w, dd, st, face, tag) in enumerate(HOUSES):
    hid = f'H{i + 1:02d}'
    rot = math.atan2(face[1] - y, face[0] - x) + math.pi / 2
    cs, sn = math.cos(rot), math.sin(rot)
    def L(lx, ly): return P(x + lx * cs - ly * sn, y + lx * sn + ly * cs)
    tier = TIER.get(hid, '')
    fill = (250, 246, 236) if tier != '自製' else (255, 236, 200)
    d.polygon([L(-w / 2, -dd / 2), L(w / 2, -dd / 2), L(w / 2, dd / 2), L(-w / 2, dd / 2)], fill=fill, outline=(60, 50, 40))
    d.line([L(-w / 2, -dd / 2), L(w / 2, -dd / 2)], fill=(200, 30, 30), width=6)
    d.line([L(0, -dd / 2), L(0, -dd / 2 - 3.2)], fill=(200, 30, 30), width=4)
    tip = L(0, -dd / 2 - 3.6); l1 = L(-.9, -dd / 2 - 2.6); r1 = L(.9, -dd / 2 - 2.6); d.polygon([tip, l1, r1], fill=(200, 30, 30))
    cxh, cyh = P(x, y); d.text((cxh - 22, cyh - 22), hid, font=F, fill=(20, 20, 20)); d.text((cxh - 30, cyh + 2), f'{st}層', font=FS, fill=(80, 80, 80))
    dist, rn, pp, ang = seg_near(x, y)
    fx_, fy_ = math.sin(rot), -math.cos(rot)   # 正面朝向（世界）
    tx, ty = pp[0] - x, pp[1] - y; tl = math.hypot(tx, ty) or 1
    facing_dot = (fx_ * tx + fy_ * ty) / tl
    rows.append((hid, tag, x, y, w, dd, st, rn, round(dist - dd / 2, 1), round(facing_dot, 2)))
d.text((20, Hd + 10), '青溪村 房子落點總圖：紅邊＝正面、紅箭頭＝朝向；格線 10 m；橘底＝核心自製、白底＝工作包', font=FB, fill=(30, 30, 30))
d.text((20, Hd + 62), '這張圖是唯一標準。AI 設計圖跟這張不一樣時，以這張為準。', font=F, fill=(160, 30, 30))
out = 'D:/chengtian/4-素材與快取/a1-scene/placement/' + ('A1_落點總圖.png' if new else 'A1_落點總圖_舊.png')
im.save(out); print(out)
for r_ in rows:
    print(*r_)
