# 12/16 村子變密：在民居旁邊找空地放附屬小屋（灶間／廂房／倉房），畫提案圖
import math, json
from PIL import Image, ImageDraw, ImageFont
src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
g = {'math': math}; exec(src[src.index('# ---------------- 平面配置'):src.index('# ---------------- 地形')], g)
HS = g['HOUSES']
fp = src[src.index('FOOTPATHS = '):]; exec(fp[:fp.index('\n')], g)
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-9
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2)); return math.hypot(px - ax - t * dx, py - ay - t * dy)
def poly_d(px, py, P): return min(seg_d(px, py, P[i], P[i + 1]) for i in range(len(P) - 1))
WAYS = [(g['ROAD_MAIN'], 3.6), (g['LANE_HOME'], 2.6), (g['PATH_WEST'], 2.2), (g['PATH_EAST'], 2.0), (g['PATH_NORTH'], 2.0),
        (g['PATH_HERB'], 1.8), (g['CREEK'], 6.0), (g['CHANNEL'], 2.2)] + [(f, 1.3) for f in g['FOOTPATHS']]
ZB = [(30, -89.5, 11, 7), (53, -56.5, 9, 13), (-64, -49, 12.5, 7), (-37.5, -62, 9, 6), (-20, -56, 10, 7), (-21, -78, 6, 6), (52, 0, 14, 14),
      (-20, -115.5, 6, 4.5), (-9.5, -131.5, 3, 3)]
def frame(h):
    x, y, w, d, _, fc, _n = h; fx, fy = fc[0] - x, fc[1] - y; L = math.hypot(fx, fy) or 1; return x, y, fx / L, fy / L, w, d
def rect_pts(cx, cy, ux, uy, hu, hv, step=.6):
    out = []; nu = max(1, int(hu * 2 / step)); nv = max(1, int(hv * 2 / step))
    for i in range(nu + 1):
        for j in range(nv + 1):
            u = -hu + 2 * hu * i / nu; v = -hv + 2 * hv * j / nv
            out.append((cx + u * ux - v * uy, cy + u * uy + v * ux))
    return out
RECTS = []   # (cx,cy,ux,uy,hu,hv)
for h in HS:
    x, y, fx, fy, w, d = frame(h); RECTS.append((x, y, fx, fy, d / 2 + .9, w / 2 + .9))
def in_rect(px, py, r):
    cx, cy, ux, uy, hu, hv = r; u = (px - cx) * ux + (py - cy) * uy; v = -(px - cx) * uy + (py - cy) * ux; return abs(u) < hu and abs(v) < hv
def free(pts, skip=()):
    for px, py in pts:
        if math.hypot(px - g['PLAZA_C'][0], py - g['PLAZA_C'][1]) < g['PLAZA_R'] + 1.5: return False
        for P, r in WAYS:
            if poly_d(px, py, P) < r: return False
        for cx, cy, hw, hd in ZB:
            if abs(px - cx) < hw and abs(py - cy) < hd: return False
        for k, r in enumerate(RECTS):
            if k in skip: continue
            if in_rect(px, py, r): return False
    return True
KINDS = [('灶間', 3.4, 3.0), ('廂房', 5.6, 3.6), ('倉房', 3.0, 2.6)]   # 名稱、寬（沿主屋側邊方向）、深
ANN = []
order = [7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]
for n, i in enumerate(order):
    x, y, fx, fy, w, d = frame(HS[i]); best = None
    for kk in range(3):
        kind, aw, ad = KINDS[(n + kk) % 3]
        for side in (1, -1):
            for back in (-.6, -.2, .2):
                if kind == '廂房':   # 廂房垂直主屋、在主屋前側邊，正面朝院子
                    v = side * (w / 2 - ad / 2 + .3); u = d / 2 + 1.4 + aw / 2
                    ux, uy = -side * -fy, side * fx   # 長邊沿主屋前後方向
                    cx, cy = x + u * fx - v * fy, y + u * fy + v * fx; fux, fuy = -fy * -side, fx * -side
                    rect = (cx, cy, fx, fy, aw / 2, ad / 2)
                else:
                    v = side * (w / 2 + .15 + aw / 2); u = back * d / 2 - (d - ad) / 2 * 0
                    cx, cy = x + u * fx - v * fy, y + u * fy + v * fx
                    rect = (cx, cy, fx, fy, ad / 2, aw / 2)
                pts = rect_pts(rect[0], rect[1], rect[2], rect[3], rect[4] + .5, rect[5] + .5)
                if free(pts, skip=(i,)) and not any(in_rect(px, py, (r[0], r[1], r[2], r[3], r[4] + .8, r[5] + .8)) for r in [a['rect'] for a in ANN] for px, py in pts):
                    # 不能蓋進自己主屋
                    if any(in_rect(px, py, (x, y, fx, fy, d / 2 + .1, w / 2 + .1)) for px, py in rect_pts(*rect)): continue
                    best = dict(house='H%02d' % (i + 1), kind=kind, side=side, rect=rect, face=(fx, fy) if kind != '廂房' else (-side * -fy * -1, -side * fx * -1)); break
            if best: break
        if best: break
    if best: ANN.append(best)
print(len(ANN)); [print(a['house'], a['kind'], a['side'], tuple(round(v, 2) for v in a['rect'][:2])) for a in ANN]
json.dump(ANN, open('annex_plan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
im = Image.open('D:/chengtian/4-素材與快取/a1-scene/placement/A1_落點總圖.png').convert('RGB'); dr = ImageDraw.Draw(im)
S = 9; X0, Y1 = -95, 70; P = lambda x, y: ((x - X0) * S, (Y1 - y) * S)
F = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 20)
COL = {'灶間': (200, 70, 40), '廂房': (40, 110, 190), '倉房': (120, 90, 30)}
for a in ANN:
    cx, cy, ux, uy, hu, hv = a['rect']
    cs = [(cx + u * ux - v * uy, cy + u * uy + v * ux) for u, v in ((hu, hv), (hu, -hv), (-hu, -hv), (-hu, hv))]
    dr.polygon([P(*c) for c in cs], fill=COL[a['kind']] + (0,), outline=(30, 30, 30))
    dr.text(P(cx + 1.5, cy + 1.5), a['kind'], font=F, fill=(20, 20, 20))
im.save('D:/chengtian/4-素材與快取/a1-scene/placement/A1_落點總圖_附屬小屋提案_1216.png')
