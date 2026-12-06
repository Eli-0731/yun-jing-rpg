# 把 match_house.py 拍的圖跟設計圖並排：python docs/execution/2026-12-01/tools/sheet.py H12 v1
import os, sys, json
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
slot, tag = sys.argv[1], sys.argv[2]
H = json.load(open(os.path.join(HERE, 'a1_houses_cameras.json'), encoding='utf-8'))['houses'][slot]
TH = 480; ims = []
for v in H['views']:
    fn = os.path.join(HERE, 'match', f'_{slot}_{v["view"]}_{tag}.png')
    if not os.path.exists(fn):
        continue
    b = v['box']
    ref = Image.open(os.path.join(HERE, 'views', f'view_{v["view"]}.jpg')).convert('RGB').crop(b)
    our = Image.open(fn).convert('RGB').crop(b)
    k = TH / ref.height; ref = ref.resize((int(ref.width * k), TH)); our = our.resize((int(our.width * k), TH))
    row = Image.new('RGB', (ref.width * 2 + 8, TH), (20, 20, 20)); row.paste(ref, (0, 0)); row.paste(our, (ref.width + 8, 0))
    d = ImageDraw.Draw(row); d.text((8, 6), f'{v["view"]} {v["side"]} design', fill=(255, 255, 0)); d.text((ref.width + 16, 6), f'model {tag}', fill=(120, 255, 120))
    ims.append(row)
S = Image.new('RGB', (max(i.width for i in ims), sum(i.height + 6 for i in ims)), (20, 20, 20)); y = 0
for i in ims:
    S.paste(i, (0, y)); y += i.height + 6
out = os.path.join(HERE, 'match', f'{slot}_{tag}.jpg'); S.save(out, quality=88); print(out)
