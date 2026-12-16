# 每一棟房子在 26 張設計圖裡長什麼樣：把房子位置投影到每個相機，裁出那一塊，拼成「這棟房子的參考圖」
#   python house_refs.py   → a1-scene/house_refs/H<編號>_<名稱>.jpg ＋ house_refs.json（每棟：哪幾張圖看得到、看到哪一面、多大）
import math, json, os, re
from PIL import Image, ImageDraw, ImageFont

PLAN = 'D:/chengtian/4-素材與快取/bark-sample/a1_plan.py'
VIEWD = 'D:/chengtian/1-進行中/codex-a1-views/out_village/'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/house_refs/'
os.makedirs(OUT, exist_ok=True)
src = open(PLAN, encoding='utf-8').read()
a = src.index('# ---------------- 平面配置'); b = src.index('# ---------------- 地形')
g = {'math': math}
exec(src[a:b], g)
HOUSES, VIEWS = g['HOUSES'], g['VIEWS']
F = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 26)


def sub(p, q): return (p[0] - q[0], p[1] - q[1], p[2] - q[2])
def dot(p, q): return p[0] * q[0] + p[1] * q[1] + p[2] * q[2]
def cross(p, q): return (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
def norm(p):
    l = math.sqrt(dot(p, p)); return (p[0] / l, p[1] / l, p[2] / l)


def project(cam, pt, W, H):
    loc, tgt, lens = cam[2], cam[3], cam[4]
    f = norm(sub(tgt, loc)); r = norm(cross(f, (0, 0, 1))); u = cross(r, f)
    d = sub(pt, loc); z = dot(d, f)
    if z <= .5:
        return None
    k = lens / 36.0
    return ((.5 + dot(d, r) / z * k) * W, (.5 - dot(d, u) / z * k * W / H) * H, z)


report = {}
for hi, (x, y, w, dd, st, face, tag) in enumerate(HOUSES):
    hgt = 4.5 if st == 1 else 7.5
    rot = math.atan2(face[1] - y, face[0] - x) + math.pi / 2
    front = (math.sin(rot), -math.cos(rot), 0)   # 本地 -Y 是正面
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            lx, ly = sx * w / 2, sy * dd / 2
            wx = x + lx * math.cos(rot) - ly * math.sin(rot); wy = y + lx * math.sin(rot) + ly * math.cos(rot)
            for z in (0, hgt):
                corners.append((wx, wy, z))
    tiles = []; rep = []
    for cam in VIEWS:
        fn = VIEWD + f'view_{cam[0]}_v001.png'
        if not os.path.exists(fn):
            continue
        im = Image.open(fn); W, H = im.size
        pr = [project(cam, c, W, H) for c in corners]
        if any(p is None for p in pr):
            continue
        xs = [p[0] for p in pr]; ys = [p[1] for p in pr]; dist = min(p[2] for p in pr)
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if x1 < 0 or x0 > W or y1 < 0 or y0 > H:
            continue
        vis = (min(x1, W) - max(x0, 0)) * (min(y1, H) - max(y0, 0)) / max(1, (x1 - x0) * (y1 - y0))
        size = (x1 - x0) / W
        if vis < .35 or size < .06 or dist > 90:
            continue
        cdir = norm(sub((x, y, 1.5), cam[2]))
        fd = -dot(cdir, front)
        side = '正面' if fd > .5 else ('背面' if fd < -.5 else '側面')
        pad = .18
        bx0 = max(0, x0 - (x1 - x0) * pad); bx1 = min(W, x1 + (x1 - x0) * pad)
        by0 = max(0, y0 - (y1 - y0) * pad); by1 = min(H, y1 + (y1 - y0) * pad)
        crop = im.crop((int(bx0), int(by0), int(bx1), int(by1))).convert('RGB')
        rep.append({'view': cam[0], 'side': side, 'size': round(size, 2), 'dist': round(dist, 1), 'box': [int(bx0), int(by0), int(bx1), int(by1)]})
        tiles.append((size, cam[0], side, crop))
    tiles.sort(key=lambda t: -t[0])
    report[f'H{hi + 1:02d}'] = {'tag': tag, 'pos': [x, y], 'face_to': list(face), 'storeys': st, 'views': rep}
    if not tiles:
        continue
    TH = 420; tiles = tiles[:6]
    ims = []
    for size, code, side, crop in tiles:
        c2 = crop.resize((max(1, int(crop.width * TH / crop.height)), TH))
        d = ImageDraw.Draw(c2); d.text((8, 6), f'{code}  {side}  {int(size * 100)}%', font=F, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
        ims.append(c2)
    S = Image.new('RGB', (sum(i.width for i in ims) + 6 * len(ims), TH + 50), (25, 25, 25))
    d = ImageDraw.Draw(S); d.text((10, 8), f'H{hi + 1:02d} {tag}  ({x}, {y})  {st} 層', font=F, fill=(255, 255, 255))
    xo = 0
    for i in ims:
        S.paste(i, (xo, 50)); xo += i.width + 6
    S.save(OUT + f'H{hi + 1:02d}_{tag.replace(" ", "_")}.jpg', quality=85)
json.dump(report, open(OUT + 'house_refs.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in report.items():
    print(k, v['tag'], [(r['view'], r['side'], r['size']) for r in sorted(v['views'], key=lambda r: -r['size'])[:4]])
