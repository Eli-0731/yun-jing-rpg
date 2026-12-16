# ST07 舊信的字（系統 python + PIL；Blender 沒有 PIL）：信紙直書一行「待我測過資質，便回來。」毛筆、墨色淡了，沒有署名
# 圖＝整張信紙 0.18 m（u）× 0.26 m（v）；白＝有墨
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random
R = random.Random(7)
W, H = 720, 1040
im = Image.new('L', (W, H), 0)
f = ImageFont.truetype('C:/Windows/Fonts/kaiu.ttf', 88)
txt = '待我測過資質，便回來。'
y = 120
for ch in txt:
    g = Image.new('L', (130, 130), 0); d = ImageDraw.Draw(g); d.text((14, 8), ch, font=f, fill=255)
    if ch in '，。': g = g.transform(g.size, Image.AFFINE, (1, 0, -22, 0, 1, -18))       # 標點靠右上
    g = g.rotate(R.uniform(-2.5, 2.5), resample=Image.BICUBIC)
    s = R.uniform(.95, 1.04); g = g.resize((int(130 * s), int(130 * s)), Image.BICUBIC)
    k = R.uniform(.72, .95); g = g.point(lambda v, k=k: int(v * k))                      # 每個字蘸墨不一樣
    im.paste(g, (int(W * .56 + R.uniform(-5, 5)), int(y)), g)
    y += (62 if ch in '，。' else 76) * R.uniform(.97, 1.03)
noise = Image.effect_noise((W, H), 60).filter(ImageFilter.GaussianBlur(1.2))             # 乾筆：筆畫裡有斑駁
im = Image.composite(im, Image.new('L', (W, H), 0), noise.point(lambda v: 255 if v > 70 else int(v * 3.6)))
im = im.filter(ImageFilter.GaussianBlur(1.1))                                            # 墨滲進紙
im.save('ST07_letter_ink.png'); print('ok', im.getbbox(), round(y))
