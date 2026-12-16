# ST09 故事那張祈願條的字：「願吾兒平安，早日回來」直寫；被雨泡過，前面的字都糊掉、暈開，只剩「回來」兩個字還看得清楚
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import random
W, H = 360, 1100; R = random.Random(26)
f = ImageFont.truetype('C:/Windows/Fonts/kaiu.ttf', 92)
txt = '願吾兒平安早日回來'
out = Image.new('L', (W, H), 0)
for i, ch in enumerate(txt):
    lay = Image.new('L', (W, H), 0); d = ImageDraw.Draw(lay)
    y = 40 + i * 112 + R.randint(-4, 4); x = W // 2 - 46 + R.randint(-5, 5)
    d.text((x, y), ch, fill=255, font=f)
    if ch in '回來':
        lay = lay.filter(ImageFilter.GaussianBlur(1.6))                       # 還看得清楚，但墨有一點暈
    else:
        k = R.uniform(.45, .7); lay = lay.point(lambda v: int(v * k))
        lay = ImageChops.offset(lay, 0, R.randint(6, 22))                     # 墨被水往下帶
        lay = lay.filter(ImageFilter.GaussianBlur(R.uniform(7, 10))).filter(ImageFilter.GaussianBlur(R.uniform(7, 10)))   # 糊掉（分兩次模糊，避免一圈圈的色階）
    out = ImageChops.lighter(out, lay)
# 整條往下流的墨痕
st = Image.new('L', (W, H), 0); d = ImageDraw.Draw(st)
for k in range(5):
    x = W // 2 + R.randint(-40, 40); d.line([(x, R.randint(100, 500)), (x + R.randint(-8, 8), R.randint(700, 1050))], fill=R.randint(40, 80), width=R.randint(6, 14))
out = ImageChops.lighter(out, st.filter(ImageFilter.GaussianBlur(9)))
noise = Image.effect_noise((W, H), 60).filter(ImageFilter.GaussianBlur(1.2))
out = ImageChops.multiply(out, noise.point(lambda v: min(255, 120 + v)))
out.save('ST09_keyslip_ink.png')
print('ok')
