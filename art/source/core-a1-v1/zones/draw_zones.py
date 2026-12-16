# 12/14 新區域提案圖：在 A1_落點總圖.png 上疊四個新區域和每件東西的位置（原圖不動）
import json, math
from PIL import Image, ImageDraw, ImageFont
S = 9; X0, Y1 = -95, 70
P = lambda x, y: ((x - X0) * S, (Y1 - y) * S)
base = Image.open('D:/chengtian/4-素材與快取/a1-scene/placement/A1_落點總圖.png').convert('RGBA')
ov = Image.new('RGBA', base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
F = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 24); FS = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 15); FB = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 30)
J = json.load(open('D:/chengtian/4-素材與快取/a1-scene/zones/zones_1214.json', encoding='utf-8'))
OWN = {'核心': (230, 120, 20), 'John': (40, 90, 200), 'Josh': (30, 140, 60), 'Eli': (150, 60, 170)}
for z in J['zones']:
    c = tuple(z['color'])
    d.polygon([P(*p) for p in z['poly']], fill=c + (110,), outline=(60, 60, 60, 255), width=3)
for zid, iid, lab, x, y, w, dd, rot, own in J['items']:
    if w == 0:
        continue
    c = OWN[own]; a = math.radians(rot); cs, sn = math.cos(a), math.sin(a)
    pts = [P(x + lx * cs - ly * sn, y + lx * sn + ly * cs) for lx, ly in ((-w/2, -dd/2), (w/2, -dd/2), (w/2, dd/2), (-w/2, dd/2))]
    d.polygon(pts, fill=c + (120,), outline=c + (255,), width=2)
for q in J.get('paths', []):
    d.line([P(*p) for p in q], fill=(205, 186, 150, 255), width=int(1.6 * S), joint='curve')
img = Image.alpha_composite(base, ov); d = ImageDraw.Draw(img)
for z in J['zones']:
    xs = [p[0] for p in z['poly']]; ys = [p[1] for p in z['poly']]
    px, py = P(min(xs), max(ys)); d.text((px + 4, py - 30), f"{z['id']} {z['name']}", font=F, fill=(20, 20, 20), stroke_width=3, stroke_fill=(255, 255, 255))
for zid, iid, lab, x, y, w, dd, rot, own in J['items']:
    if w == 0:
        continue
    px, py = P(x, y); t = iid if not iid.endswith('b') else iid[:-1]
    if iid in ('PAD', 'TER'):
        continue
    d.text((px - 14, py - 8), t, font=FS, fill=OWN[own], stroke_width=2, stroke_fill=(255, 255, 255))
H = base.size[1]
d.rectangle([0, H - 118, base.size[0], H], fill=(236, 230, 214))
d.text((20, H - 112), '12/14 新區域提案：Z1 曬穀場、Z2 農家後院、Z3 修渠工地、Z4 溪西菜梯田（北邊先留空）', font=FB, fill=(30, 30, 30))
x0 = 20
for k, v in OWN.items():
    d.rectangle([x0, H - 60, x0 + 26, H - 34], fill=v); d.text((x0 + 32, H - 64), k, font=F, fill=(30, 30, 30)); x0 += 120
d.text((x0 + 20, H - 64), '框＝每件東西的大小和位置；原本的落點總圖沒有改', font=F, fill=(120, 30, 30))
out = 'D:/chengtian/4-素材與快取/a1-scene/placement/A1_落點總圖_新區域提案_1214.png'
img.convert('RGB').save(out); print(out)
