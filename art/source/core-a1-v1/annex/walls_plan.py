# 12/16 院牆：有附屬小屋的民居，屋後用院牆圍一個後院（ㄇ字形，後牆中間留後門）；碰到路、溪、別的房子就斷開
import math, json
src = open('D:/chengtian/4-素材與快取/a1-scene/annex/annex_plan.py', encoding='utf-8').read()
exec(src[:src.index('KINDS = ')])
ANN = json.load(open('D:/chengtian/4-素材與快取/a1-scene/annex/annex_plan.json', encoding='utf-8'))
AR = [(a['rect'][0], a['rect'][1], a['rect'][2], a['rect'][3], a['rect'][4] + .3, a['rect'][5] + .3) for a in ANN]
OUT = []
for a in ANN:
    i = int(a['house'][1:]) - 1; x, y, fx, fy, w, d = frame(HS[i]); s = a['side']
    L = lambda u, v: (x + u * fx - v * fy, y + u * fy + v * fx)
    D = 4.2; ub = -d / 2 - D; vs = s * (w / 2 + 3.4); vo = -s * (w / 2 + .5)
    path = [(-d / 2 + .2, vs), (ub, vs), (ub, vo), (-d / 2 + .2, vo)]
    for k in range(3):
        (u0, v0), (u1, v1) = path[k], path[k + 1]; Ls = math.hypot(u1 - u0, v1 - v0); n = max(1, round(Ls / 2.0))
        for j in range(n):
            t = (j + .5) / n
            if k == 1 and abs(t - .5) < .5 / n + 1e-6: continue          # 後門
            u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t; px, py = L(u, v)
            ends = [L(u0 + (u1 - u0) * (j + q) / n, v0 + (v1 - v0) * (j + q) / n) for q in (.05, .5, .95)]
            if not free(ends, skip=(i,)): continue
            if any(in_rect(ex, ey, r) for r in AR for ex, ey in ends): continue
            du, dv = u1 - u0, v1 - v0; dx, dy = du * fx - dv * fy, du * fy + dv * fx
            OUT.append(dict(house=a['house'], x=px, y=py, rot=math.atan2(dy, dx), len=Ls / n))
print('WALLS', len(OUT)); json.dump(OUT, open('D:/chengtian/4-素材與快取/a1-scene/annex/walls_plan.json', 'w'), indent=1)
from collections import Counter; print(Counter(o['house'] for o in OUT))
