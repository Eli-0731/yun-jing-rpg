# ST06 刻字瓦的高度圖（系統 python + PIL；Blender 沒有 PIL）：瓦背直書兩行「戊辰年」「此屋曾住過一位客人」，像用釘子刻的——細、歪、深淺不一
# 圖＝整片瓦背 0.22 m（u）× 0.25 m（v）；白＝刻下去
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random
R = random.Random(6)
W, H = 1056, 1200
im = Image.new('L', (W, H), 0)
f = ImageFont.truetype('C:/Windows/Fonts/kaiu.ttf', 92)
def col(txt, x0, y0, step):
    y = y0
    for ch in txt:
        g = Image.new('L', (140, 140), 0); d = ImageDraw.Draw(g); d.text((20, 10), ch, font=f, fill=255)
        g = g.filter(ImageFilter.MinFilter(3))                                   # 筆畫變細：刻的，不是寫的
        g = g.rotate(R.uniform(-6, 6), resample=Image.BICUBIC)
        sc = R.uniform(.92, 1.06); g = g.resize((int(140 * sc), int(140 * sc)), Image.BICUBIC)
        g = g.point(lambda v, k=R.uniform(.7, 1.0): int(v * k))                 # 每個字用力不一樣
        im.paste(Image.eval(g, lambda v: v), (int(x0 + R.uniform(-7, 7)), int(y)), g)
        y += step * R.uniform(.94, 1.05)
col('戊辰年', 560, 150, 104)
col('此屋曾住過一位客人', 400, 150, 104)
im = im.filter(ImageFilter.GaussianBlur(1.6))                                    # V 形刻槽
im.save('ST06_carve.png'); print('ok', im.getbbox())
