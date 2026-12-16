import math, random
from PIL import Image, ImageDraw, ImageFilter
OUT="D:/chengtian/4-素材與快取/a1-scene/story/ST02_formation_base/"
R=random.Random(902)
RAD=1.6
# ---- 1. 刻紋高度圖（4096 px ＝ 3.2 m）----
S = 4096; PX = S / (2 * RAD); C = S / 2
img = Image.new('L', (S, S), 160); d = ImageDraw.Draw(img)
BANDS = [.40, .52, .63, .75, .86, .98, 1.10, 1.22, 1.34, 1.46]    # 紋帶的邊界（半徑）


def circ(r, w, v):
    d.ellipse((C - r * PX, C - r * PX, C + r * PX, C + r * PX), outline=v, width=max(1, int(w * PX)))


for r in BANDS: circ(r, .011, 70)                                 # 紋帶之間的刻線
GL = []                                                           # 小紋樣：像字又像花


def glyph(sz):
    t = Image.new('L', (sz, sz), 0); g = ImageDraw.Draw(t); w = max(3, sz // 7); k = R.random()
    if k < .35:        # 回紋：方框缺一邊＋裡面一筆
        m = sz // 6; g.rectangle((m, m, sz - m, sz - m), outline=255, width=w); side = R.randrange(4)
        cut = [(m + w, m - 1, sz - m - w, m + w), (sz - m - w, m + w, sz - m + 1, sz - m - w), (m + w, sz - m - w, sz - m - w, sz - m + 1), (m - 1, m + w, m + w, sz - m - w)][side]
        g.rectangle(cut, fill=0); c = sz // 2; g.line((c, m + 2 * w, c, sz - m - 2 * w), fill=255, width=w); g.line((c, c, sz - m - 2 * w, c), fill=255, width=w)
    elif k < .6:       # 小花：四瓣＋中心點
        c = sz / 2; pr = sz * .2
        for a in range(4):
            x, y = c + math.cos(a * math.pi / 2) * pr, c + math.sin(a * math.pi / 2) * pr; g.ellipse((x - pr * .7, y - pr * .7, x + pr * .7, y + pr * .7), outline=255, width=w)
        g.ellipse((c - w, c - w, c + w, c + w), fill=255)
    else:              # 像字：幾筆橫豎
        for _ in range(R.randint(3, 5)):
            if R.random() < .5: y = R.randint(sz // 6, sz * 5 // 6); x0 = R.randint(sz // 8, sz // 2); g.line((x0, y, R.randint(sz // 2, sz * 7 // 8), y), fill=255, width=w)
            else: x = R.randint(sz // 6, sz * 5 // 6); y0 = R.randint(sz // 8, sz // 2); g.line((x, y0, x, R.randint(sz // 2, sz * 7 // 8)), fill=255, width=w)
    return t


for r0, r1 in zip(BANDS, BANDS[1:]):
    rm = (r0 + r1) / 2; hb = (r1 - r0) * .72; n = int(2 * math.pi * rm / (hb * 1.12)); sz = int(hb * PX)
    for i in range(n):
        a = 2 * math.pi * i / n; t = glyph(sz).rotate(-math.degrees(a) - 90, resample=Image.BICUBIC, expand=True)
        x, y = C + math.cos(a) * rm * PX - t.width / 2, C + math.sin(a) * rm * PX - t.height / 2
        img.paste(Image.new('L', t.size, 85), (int(x), int(y)), t)
# 中心圓盤：放射花紋
cr = .34 * PX
for k in range(16):
    a = k * math.pi / 8; d.line((C + math.cos(a) * cr * .25, C + math.sin(a) * cr * .25, C + math.cos(a) * cr * .85, C + math.sin(a) * cr * .85), fill=85, width=12)
    d.ellipse((C + math.cos(a) * cr * .9 - 14, C + math.sin(a) * cr * .9 - 14, C + math.cos(a) * cr * .9 + 14, C + math.sin(a) * cr * .9 + 14), outline=85, width=8)
circ(.12, .010, 85); circ(.34, .014, 70)
img = img.filter(ImageFilter.GaussianBlur(2.2))
img.save(OUT + 'ST02_carve_height.png')


