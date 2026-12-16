# 青溪村房子落點規則（12/01，使用者：每棟放哪、面向哪一定要清楚，跟 AI 圖不同時以我們為準）
#   沿路：正面跟路平行、面向路，前牆離路邊 2.5 m（門前一條小院）
#   廣場：圍一圈面向老樟樹，前牆離廣場邊 1.5 m，路口（西、南、東南、東、北）留空
#   離路遠的：自己一條小路（FOOTPATHS）通到門口，正面朝小路來的方向
#   → placement/houses_final.json（給 a1_plan.py 用）＋ placement/tiers.json
import math, json
src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
a = src.index('# ---------------- 平面配置'); b = src.index('# ---------------- 地形')
g = {'math': math}; exec(src[a:b], g)
H = g['HOUSES']
ROAD = {'main': (g['ROAD_MAIN'], 2.4), 'lane': (g['LANE_HOME'], 1.7), 'west': (g['PATH_WEST'], 1.5), 'north': (g['PATH_NORTH'], 1.4), 'east': (g['PATH_EAST'], 1.8)}
PC, PR = g['PLAZA_C'], g['PLAZA_R']


def near(pts, x, y):
    best = None
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
        px, py = ax + t * dx, ay + t * dy; dd = math.hypot(x - px, y - py)
        if best is None or dd < best[0]:
            L = math.sqrt(L2); best = (dd, (px, py), (dx / L, dy / L))
    return best


# 每棟：規則與參數
RULE = {
    'H01': ('ring', 205), 'H02': ('ring', 232), 'H03': ('ring', 141), 'H04': ('ring', 111), 'H05': ('ring', 59), 'H06': ('ring', 28), 'H07': ('ring', 335),
    'H22': ('road', 'main', -35), 'H21': ('road', 'main', -47), 'H23': ('road', 'main', -53), 'H24': ('road', 'main', -68),
    'H14': ('road', 'main', -92), 'H15': ('road', 'main', -89.5),
    'H08': ('road', 'lane', None), 'H09': ('road', 'lane', None), 'H10': ('road', 'lane', None), 'H11': ('road', 'lane', None),
    'H12': ('road', 'lane', None), 'H13': ('road', 'lane', None),
    'H16': ('road', 'north', None), 'H17': ('road', 'north', None),
    'H19': ('road', 'west', None),
    'H18': ('fixed', (-29.5, -34), (-45, -34)),       # 洗衣戶：12/01 晚 使用者——山牆亮窗正面朝溪、門在右側（南）；往岸裡退，不壓溪岸
    'H20': ('fixed', (-63, 4), (-50, 2)),            # 漁戶：正面朝溪
    'H25': ('fixed', (36, 20), (22, 8)),             # 東北院子：朝廣場東北路口
    'H26': ('fixed', (-27, -44), (-22, -56)),        # 藥農：朝南看藥田
}
out = []; FOOT = []
for i, (x, y, w, d, st, face, tag) in enumerate(H):
    hid = f'H{i + 1:02d}'; r = RULE[hid]
    if r[0] == 'ring':
        ang = math.radians(r[1]); rad = PR - .5 + d / 2   # 12/01 晚：往內 3 m，房子緊靠攤位（設計圖 P1–P4）
        cx, cy = PC[0] + rad * math.cos(ang), PC[1] + rad * math.sin(ang)
        out.append([round(cx, 2), round(cy, 2), w, d, st, list(PC), tag])
    elif r[0] == 'road':
        pts, hw = ROAD[r[1]]
        yy = r[2] if r[2] is not None else y
        if r[2] is not None:   # 主路：沿 y 找點，房子放在原本那一側
            dd, p, t = near(pts, x, yy)
            p = (p[0], p[1]); dd, p, t = near(pts, p[0], yy)
            # 找主路在 yy 的 x
            for k in range(len(pts) - 1):
                (ax, ay), (bx, by) = pts[k], pts[k + 1]
                if min(ay, by) <= yy <= max(ay, by):
                    tt = (yy - ay) / (by - ay); p = (ax + tt * (bx - ax), yy); L = math.hypot(bx - ax, by - ay); t = ((bx - ax) / L, (by - ay) / L); break
        else:
            dd, p, t = near(pts, x, y)
        n = (-t[1], t[0])
        if (x - p[0]) * n[0] + (y - p[1]) * n[1] < 0:
            n = (-n[0], -n[1])
        off = hw + 2.5 + d / 2
        cx, cy = p[0] + n[0] * off, p[1] + n[1] * off
        out.append([round(cx, 2), round(cy, 2), w, d, st, [round(p[0], 2), round(p[1], 2)], tag])
    else:
        (cx, cy), fpt = r[1], r[2]
        out.append([cx, cy, w, d, st, list(fpt), tag])
        # 小路：門口 → 最近的路
        rot = math.atan2(fpt[1] - cy, fpt[0] - cx)
        door = (cx + math.cos(rot) * (d / 2 + 1), cy + math.sin(rot) * (d / 2 + 1))
        best = None
        for nm, (pts, hw) in ROAD.items():
            q = near(pts, *door)
            if best is None or q[0] < best[0]:
                best = q
        pd = math.hypot(door[0] - PC[0], door[1] - PC[1]) - PR
        tgt = best[1] if best[0] < pd else (PC[0] + (door[0] - PC[0]) * PR / (pd + PR), PC[1] + (door[1] - PC[1]) * PR / (pd + PR))
        mid = ((door[0] + tgt[0]) / 2 + (tgt[1] - door[1]) * .12, (door[1] + tgt[1]) / 2 - (tgt[0] - door[0]) * .12)
        FOOT.append([[round(door[0], 2), round(door[1], 2)], [round(mid[0], 2), round(mid[1], 2)], [round(tgt[0], 2), round(tgt[1], 2)]])

# 檢查重疊（外接圓近似＋矩形角點）
def corners(h):
    x, y, w, d, st, f, tag = h
    rot = math.atan2(f[1] - y, f[0] - x) + math.pi / 2; c, s = math.cos(rot), math.sin(rot)
    return [(x + lx * c - ly * s, y + lx * s + ly * c) for lx, ly in ((-w / 2 - 1, -d / 2 - 1), (w / 2 + 1, -d / 2 - 1), (w / 2 + 1, d / 2 + 1), (-w / 2 - 1, d / 2 + 1))]


def inside(p, poly):
    c = False
    for i in range(4):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 4]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            c = not c
    return c


bad = []
for i in range(len(out)):
    for j in range(i + 1, len(out)):
        A, B = corners(out[i]), corners(out[j])
        if any(inside(p, B) for p in A) or any(inside(p, A) for p in B):
            bad.append((f'H{i + 1:02d}', f'H{j + 1:02d}'))
# 房子壓到路？
for i, h in enumerate(out):
    for p in corners(h):
        for nm, (pts, hw) in ROAD.items():
            if near(pts, *p)[0] < hw - .2:
                bad.append((f'H{i + 1:02d}', '壓到路 ' + nm)); break
# 設計圖相機：站的地方和往前 10 m 不能被房子擋住
for cam in g['VIEWS']:
    if cam[0].startswith('OV'):
        continue
    (cx_, cy_, cz_), (tx_, ty_, tz_) = cam[2], cam[3]
    L_ = math.hypot(tx_ - cx_, ty_ - cy_) or 1
    for k in range(0, 21):
        q = (cx_ + (tx_ - cx_) / L_ * k * .5, cy_ + (ty_ - cy_) / L_ * k * .5)
        for i, h in enumerate(out):
            if inside(q, corners(h)):
                bad.append((cam[0], f'鏡頭被 H{i + 1:02d} 擋住（{k * .5} m）')); break
print('重疊／壓路／擋鏡頭：', sorted(set(bad)))
TIERS = {h: '自製' for h in ('H01', 'H03', 'H06', 'H07', 'H10', 'H14', 'H15', 'H18', 'H22', 'H23')}
TIERS.update({f'H{k:02d}': '工作包' for k in range(1, 27) if f'H{k:02d}' not in TIERS})
json.dump({'houses': out, 'footpaths': FOOT}, open('D:/chengtian/4-素材與快取/a1-scene/placement/houses_final.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(TIERS, open('D:/chengtian/4-素材與快取/a1-scene/placement/tiers.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for i, h in enumerate(out):
    print(f'H{i + 1:02d}', h[:2], '←', H[i][:2])
