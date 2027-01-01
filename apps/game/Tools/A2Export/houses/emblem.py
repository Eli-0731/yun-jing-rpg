# 酒旗、茶幌的布面圖（自己畫：罐子、茶葉），邊緣毛掉
from PIL import Image, ImageDraw, ImageFilter
import random, math
O = 'D:/chengtian/4-素材與快取/a2-plan/houses/'


def cloth(fn, base, draw, seed):
    R = random.Random(seed); W, H = 1024, 1360; im = Image.new('RGBA', (W, H), (*base, 255)); draw(ImageDraw.Draw(im), W, H)
    n = Image.effect_noise((W // 4, H // 4), 60).resize((W, H), 3).convert('L'); dark = Image.blend(im, Image.new('RGBA', (W, H), (70, 40, 30, 255)), .28)
    im = Image.composite(im, dark, n.point(lambda v: min(255, max(0, (v - 90) * 3)))); a = Image.new('L', (W, H), 255); q = ImageDraw.Draw(a)
    for x in range(0, W, 5):
        h = 26 + 22 * abs(math.sin(x * .021 + seed)) + R.uniform(0, 34) + (60 if R.random() < .03 else 0); q.rectangle((x, H - h, x + 5, H), fill=0)
    for side in (0, 1):
        for y in range(0, H, 6):
            h = 3 + R.uniform(0, 10); q.rectangle((0, y, h, y + 6) if side == 0 else (W - h, y, W, y + 6), fill=0)
    im.putalpha(a.filter(ImageFilter.GaussianBlur(1.2))); im.save(fn)


def jar(d, W, H):
    c, o = (196, 152, 96), (84, 34, 22)
    P = [(-.13, .30), (-.20, .37), (-.255, .47), (-.25, .58), (-.19, .68), (-.12, .73), (.12, .73), (.19, .68), (.25, .58), (.255, .47), (.20, .37), (.13, .30)]
    p = [((.5 + x) * W, y * H) for x, y in P]; d.polygon(p, fill=c); d.line(p + [p[0]], fill=o, width=13, joint='curve')
    s = [((.5 + x) * W, (y + (.030 if i % 2 else 0)) * H) for i, (x, y) in enumerate([(-.20, .345), (-.15, .34), (-.10, .345), (-.05, .34), (0, .345), (.05, .34), (.10, .345), (.15, .34), (.20, .345)])]
    q = [((.5 - .13) * W, .255 * H)] + s + [((.5 + .13) * W, .255 * H)]; d.polygon(q, fill=(196, 120, 82)); d.line(q + [q[0]], fill=o, width=10)
    d.rounded_rectangle(((.5 - .145) * W, .222 * H, (.5 + .145) * W, .262 * H), 16, fill=c, outline=o, width=10)


def leaf(d, W, H):
    """兩葉一芽，彎梗"""
    c = (206, 180, 112); o = (112, 44, 26)
    def lf(b, t, wd, bend):
        P, Q = [], []
        for i in range(25):
            u = i / 24; x = b[0] + (t[0] - b[0]) * u; y = b[1] + (t[1] - b[1]) * u; L = math.hypot(t[0] - b[0], t[1] - b[1]); nx, ny = -(t[1] - b[1]) / L, (t[0] - b[0]) / L; k = bend * math.sin(math.pi * u); w = wd * math.sin(math.pi * u ** .8) ** .9
            P.append((x + nx * (k + w), y + ny * (k + w))); Q.append((x + nx * (k - w), y + ny * (k - w)))
        d.polygon(P + Q[::-1], fill=c); d.line(P + Q[::-1] + [P[0]], fill=o, width=7, joint='curve'); d.line([((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(P, Q)], fill=o, width=6)
    b = (.50 * W, .60 * H); st = [(b[0] + .035 * W * math.sin(i / 12 * 2.4), b[1] + i / 12 * .17 * H) for i in range(13)]; d.line(st, fill=c, width=20, joint='curve')
    lf(b, (.20 * W, .33 * H), 62, -34); lf(b, (.80 * W, .36 * H), 62, 34); lf(b, (.53 * W, .21 * H), 34, 8)


cloth(O + 'flag_jar.png', (84, 14, 11), jar, 1); cloth(O + 'flag_tea.png', (82, 15, 12), leaf, 2); print('ok')
