# ST12 刻紋石壩：上游面刻的人名高度圖（系統 python + PIL；Blender 沒有 PIL）
# r2：照參考圖 scene.png——名字刻在下層四塊大石的正面，每塊一組 3 欄直書；缺口右邊那塊左上角刻缺月
# 圖＝壩正面 6.0 m（u）× 1.1 m（v，z=0 在底）；1 px = 1 mm；白＝刻下去。越舊越淺越糊
# 下層大石的位置要跟 st12_weir.py 的 LOW 一樣
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random
R = random.Random(12)
W, H = 6000, 1100
LOW = [(-2.35, 1.25, .75), (-1.05, 1.3, .55), (1.0, 1.3, .25), (2.25, 1.2, .1)]      # (中心 x, 寬, 年代 0 新–1 舊)
im = Image.new('L', (W, H), 0)
F = ['C:/Windows/Fonts/kaiu.ttf', 'C:/Windows/Fonts/mingliu.ttc']
SUR = '林陳黃周吳鄭王何許葉蘇宋江方程梁董蕭曾呂盧田石韓唐馮朱楊劉'
GIV = '阿福春生桂香永安德順長發來旺金玉蓮梅英秀滿禾青泉雲根樹明山水'
def name(): return R.choice(SUR) + ''.join(R.choice(GIV) for _ in range(2))
def px(x): return int((x + 3.0) * 1000)
def py(z): return int((1.1 - z) * 1000)
def carve(txt, x, y0, sz, depth, age, font):
    f = ImageFont.truetype(font, sz); y = y0
    for ch in txt:
        g = Image.new('L', (sz + 30, sz + 30), 0); d = ImageDraw.Draw(g); d.text((12, 4), ch, font=f, fill=255)
        g = g.filter(ImageFilter.MinFilter(3))
        g = g.rotate(R.uniform(-4, 4), resample=Image.BICUBIC)
        g = g.point(lambda v, k=depth * R.uniform(.82, 1.0): int(v * k))
        if age > .4: g = g.filter(ImageFilter.GaussianBlur(1.5 + 5 * age))
        im.paste(g, (int(x - sz / 2 + R.uniform(-4, 4)), int(y)), g)
        y += sz * R.uniform(1.0, 1.08)
specials = {0: '沈岳', 3: '霽弦'}                     # 故事裡的人：沈岳刻在老的那塊，霽弦刻在最新的那塊
for bi, (cx, w, age) in enumerate(LOW):
    font = F[bi % 2]; cols = 3
    x0 = cx + (.3 if bi == 2 else 0)                 # 缺月那塊：名字往右讓出左上角
    sz = R.randint(88, 100); step = sz * 1.55
    xs = [x0 + (k - (cols - 1) / 2) * step / 1000 for k in range(cols)][::-1]          # 直書：右欄先
    for k, x in enumerate(xs):
        n = specials[bi] if (bi in specials and k == 1) else name()
        a = max(0, min(1, age + R.uniform(-.15, .15)))
        carve(n, px(x), py(.64) + R.randint(-20, 20), sz, .6 + .4 * (1 - a), a, font)
# 缺月：一彎月亮缺了一角（刻得最深、最清楚），缺口右邊那塊的左上
cm = Image.new('L', (230, 230), 0); d = ImageDraw.Draw(cm)
d.ellipse((15, 15, 215, 215), fill=255); d.ellipse((70, 0, 250, 190), fill=0)
d.polygon([(20, 150), (85, 230), (0, 230)], fill=0)
cm = cm.filter(ImageFilter.GaussianBlur(3))
im.paste(cm, (px(.80) - 115, py(.72)), cm)
noise = Image.effect_noise((W, H), 50).filter(ImageFilter.GaussianBlur(1.5))
im = Image.composite(im, Image.new('L', (W, H), 0), noise.point(lambda v: 255 if v > 60 else int(v * 4)))
im = im.filter(ImageFilter.GaussianBlur(1.8))
im.save('ST12_carve.png'); print('ok', im.getbbox())
