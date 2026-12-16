# ST03 青銅燈罩鏤空紋樣：白＝銅、黑＝鏤空。三種板：上帶(卷草)、中板(圓形團花)、下帶(卷葉)
import math, random
from PIL import Image, ImageDraw, ImageFilter
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST03_bronze_lamp/'
R = random.Random(1203)


def scroll(d, cx, cy, r, a0, turns, w, flip=1):
    pts = []
    for i in range(60):
        t = i / 59; a = a0 + flip * t * turns * 2 * math.pi; rr = r * (1 - .75 * t)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.line(pts, fill=255, width=w, joint='curve')


def frame(d, W, H, b):
    d.rectangle((0, 0, W - 1, H - 1), outline=255, width=b)


def mid(W=512, H=430):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); frame(d, W, H, 34)
    cx, cy = W / 2, H / 2; R0 = min(W, H) * .40
    for gy in range(-1, H // 36 + 2):                                                          # 底紋：一枚枚相扣的錢紋，讓鏤空變密
        for gx in range(-1, W // 36 + 2):
            x, y = gx * 36 + (18 if gy % 2 else 0), gy * 36; d.ellipse((x - 25, y - 25, x + 25, y + 25), outline=255, width=8)
    d.ellipse((cx - R0 - 6, cy - R0 - 6, cx + R0 + 6, cy + R0 + 6), fill=0)
    d.ellipse((cx - R0, cy - R0, cx + R0, cy + R0), outline=255, width=26)                   # 外圈
    d.ellipse((cx - R0 * .3, cy - R0 * .3, cx + R0 * .3, cy + R0 * .3), fill=255)            # 花心
    d.ellipse((cx - R0 * .16, cy - R0 * .16, cx + R0 * .16, cy + R0 * .16), fill=0)
    d.ellipse((cx - R0 * .09, cy - R0 * .09, cx + R0 * .09, cy + R0 * .09), fill=255)
    for k in range(8):                                                                         # 八瓣
        a = k * math.pi / 4; px, py = cx + math.cos(a) * R0 * .58, cy + math.sin(a) * R0 * .58; pr = R0 * .22
        d.ellipse((px - pr, py - pr, px + pr, py + pr), outline=255, width=17)
        for r0_, r1_ in ((.28, .38), (.78, 1.0)): d.line((cx + math.cos(a) * R0 * r0_, cy + math.sin(a) * R0 * r0_, cx + math.cos(a) * R0 * r1_, cy + math.sin(a) * R0 * r1_), fill=255, width=10)
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):                                        # 四角卷草
        x0, y0 = cx + sx * (W / 2 - 62), cy + sy * (H / 2 - 62)
        scroll(d, x0, y0, 42, math.atan2(-sy, -sx), 1.5, 15, sx * sy)
    return im


def band(W=512, H=200, kind=0):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); frame(d, W, H, 26)
    n = 3; cw = W / n
    for gy in range(-1, H // 24 + 2):                                                      # 帶子底下的小錢紋
        for gx in range(-1, W // 24 + 2):
            x, y = gx * 24 + (12 if gy % 2 else 0), gy * 24; d.ellipse((x - 16, y - 16, x + 16, y + 16), outline=255, width=6)
    for i in range(n): d.ellipse((cw * (i + .5) - H * .42, H / 2 - H * .36, cw * (i + .5) + H * .42, H / 2 + H * .36), fill=0)
    for i in range(n):
        cx = cw * (i + .5); cy = H / 2
        if kind == 0:                                                                          # 上帶：兩個背對的卷草
            scroll(d, cx - cw * .22, cy, H * .32, 0, 1.4, 15, 1); scroll(d, cx + cw * .22, cy, H * .32, math.pi, 1.4, 15, -1)
            d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=255)
        else:                                                                                  # 下帶：卷葉向上
            d.line((cx, H - 20, cx, cy - H * .25), fill=255, width=14)
            scroll(d, cx - cw * .18, cy, H * .28, -math.pi / 2, 1.3, 15, -1); scroll(d, cx + cw * .18, cy, H * .28, -math.pi / 2, 1.3, 15, 1)
    d.line((0, 20, W, 20), fill=255, width=6); d.line((0, H - 20, W, H - 20), fill=255, width=6)
    return im


for nm, im in (('mid', mid()), ('top', band(kind=0)), ('bot', band(kind=1))):
    im.filter(ImageFilter.GaussianBlur(1.2)).save(OUT + f'ST03_pierce_{nm}.png')
print('ok')
