# 把 house_match.py 的結果拼成對照圖：每列 左＝設計圖、右＝我們
import json, sys
from PIL import Image, ImageDraw, ImageFont
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
VIEWD = 'D:/chengtian/1-進行中/codex-a1-views/out_village/'
slot, tag = sys.argv[1], sys.argv[2]
rows = json.load(open(A1 + f'match/_{slot}_{tag}.json', encoding='utf-8'))
F = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 24)
TH = 480; ims = []
for r, fn in rows:
    b = r['box']
    ref = Image.open(VIEWD + f'view_{r["view"]}_v001.png').convert('RGB').crop(b)
    our = Image.open(fn).convert('RGB').crop(b)
    s = TH / ref.height
    ref = ref.resize((int(ref.width * s), TH)); our = our.resize((int(our.width * s), TH))
    row = Image.new('RGB', (ref.width * 2 + 8, TH), (20, 20, 20)); row.paste(ref, (0, 0)); row.paste(our, (ref.width + 8, 0))
    dd = ImageDraw.Draw(row)
    dd.text((8, 6), f'{r["view"]} {r["side"]} 設計圖', font=F, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    dd.text((ref.width + 16, 6), f'模型 {tag}', font=F, fill=(120, 255, 120), stroke_width=3, stroke_fill=(0, 0, 0))
    ims.append(row)
W = max(i.width for i in ims)
S = Image.new('RGB', (W, sum(i.height + 6 for i in ims)), (20, 20, 20)); yo = 0
for i in ims:
    S.paste(i, (0, yo)); yo += i.height + 6
S.save(A1 + f'match/{slot}_{tag}.jpg', quality=88)
print('sheet', A1 + f'match/{slot}_{tag}.jpg')
