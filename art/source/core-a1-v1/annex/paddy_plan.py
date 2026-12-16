# 12/16 加稻田：沿現有稻田格（x 間距 15、y 間距 16，田 14×15）往外找空格
import math, json
src = open('D:/chengtian/4-素材與快取/a1-scene/annex/annex_plan.py', encoding='utf-8').read()
exec(src[:src.index('KINDS = ')])
OLD = {(22 + 15 * i, -105 - 16 * j) for i in range(3) for j in range(3)} | {(22, -153)}
ANN = json.load(open('annex_plan.json', encoding='utf-8')); WP = json.load(open('walls_plan.json'))
NEW = []
for i in range(-2, 5):
    for j in range(-4, 4):
        cx, cy = 22 + 15 * i, -105 - 16 * j
        if (cx, cy) in OLD: continue
        pts = [(cx + u, cy + v) for u in (-7, -3.5, 0, 3.5, 7) for v in (-7.5, -3.75, 0, 3.75, 7.5)]
        if not free(pts): continue
        if any(abs(a['rect'][0] - cx) < 9 and abs(a['rect'][1] - cy) < 9.5 for a in ANN): continue
        if any(abs(w['x'] - cx) < 8 and abs(w['y'] - cy) < 8.5 for w in WP): continue
        NEW.append((cx, cy))
print(len(NEW), NEW); json.dump(NEW, open('paddy_plan.json', 'w'))
