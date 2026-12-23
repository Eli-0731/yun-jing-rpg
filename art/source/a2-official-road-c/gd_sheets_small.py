"""Comparison sheets of GD02 / GD08 / GD34 from the gd_view.py renders.  python gd_sheets_small.py <render root> <concept crops>
render root holds <module>/<tag>: fin (all views, baked LOD0, lamp posts with the LF02a stand-in), r1 (the first round), n0 / n1 / n2 (LOD0-2
without Detail_*)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R, C = Path(sys.argv[1]), Path(sys.argv[2])
ROOT = Path(__file__).resolve().parents[3]
P = ROOT / 'art/previews/a2-official-road-c'
F = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 26)
im = lambda p: Image.open(p).convert('RGB')


def sheet(asset, name, rows, w):
    out = []
    for row in rows:
        ar = [p.width / p.height for p, _ in row]
        h = round((w - 6 * (len(row) - 1)) / sum(ar))
        line = Image.new('RGB', (w, h + 40), (28, 28, 28))
        d, x = ImageDraw.Draw(line), 0
        for (p, t), a in zip(row, ar):
            line.paste(p.resize((round(h * a), h), Image.LANCZOS), (x, 40))
            d.text((x + 8, 2), t, font=F, fill=(240, 236, 220))
            x += round(h * a) + 6
        out.append(line)
    s = Image.new('RGB', (w, sum(l.height for l in out)))
    y = 0
    for l in out:
        s.paste(l, (0, y)); y += l.height
    (P / asset).mkdir(parents=True, exist_ok=True)
    s.save(P / asset / name, quality=90)
    print(P / asset / name, s.size)


def crop(p, x0, y0, x1, y1):
    return p.crop((round(x0 * p.width), round(y0 * p.height), round(x1 * p.width), round(y1 * p.height)))


REF = ROOT / 'art/references'
v = lambda m, n, t='fin': im(R / m / t / f'{n}.png')
tall = lambda m, n, t='fin': crop(v(m, n, t), .12, .02, .88, .98)
# --- GD02
a = 'GD02_ForkSignpost'
sheet(a, 'GD02-vs-S1.jpg', [[(im(C / 'S1_sign.jpg'), '設計圖 S1（只畫一塊牌）'), (crop(v('gd02', 'S1'), .25, .10, .75, .90), '模型，低斜的暖光'), (crop(v('gd02', 'road'), .15, .12, .85, .97), '模型，眼高、白天光')]], 2000)
sheet(a, 'GD02-vs-three-view.jpg', [[(im(REF / 'GD02/sign-three-view-cand-2.png'), '三視圖')], [(tall('gd02', 'front'), '模型正面'), (tall('gd02', 'side'), '側面'), (tall('gd02', 'back'), '背面')]], 1600)
sheet(a, 'GD02-views.jpg', [[(v('gd02', 'boards'), '兩塊牌'), (v('gd02', 'carving'), '刻紋近看')], [(v('gd02', 'foot'), '柱腳壓石')]], 2000)
sheet(a, 'GD02-first-vs-final.jpg', [[(v('gd02', 'boards', 'r1'), '第一輪'), (v('gd02', 'boards'), '定稿（烘焙後）')], [(v('gd02', 'foot', 'r1'), '第一輪'), (v('gd02', 'foot'), '定稿')]], 2000)
# --- GD34
for m, a, pic, shot, ref, k in (('gd34a', 'GD34a_LampPost_Straight', 'S1_lamp.jpg', 'S1', 'lamp-a-three-view-cand-3.png', 'S1'), ('gd34b', 'GD34b_LampPost_Leaning', 'V2_lamp.jpg', 'V2', 'lamp-b-three-view-cand-3.png', 'V2（圖裡是方燈籠）')):
    s = a[:5]
    sheet(a, f'{s}-vs-{shot}.jpg', [[(im(C / pic), f'設計圖 {k}'), (crop(v(m, shot), .22, .10, .72, .98), '模型＋LF02a 燈籠，暖光'), (crop(v(m, 'road'), .15, .10, .75, .95), '模型，眼高、白天光')]], 2000)
    sheet(a, f'{s}-vs-three-view.jpg', [[(im(REF / 'GD34' / ref), '三視圖')], [(tall(m, 'front'), '模型正面（燈籠只是示意）'), (tall(m, 'side'), '側面'), (tall(m, 'back'), '背面')]], 1600)
    rows = [[(v(m, 'arm'), '橫木、斜撐'), (v(m, 'hook'), '掛鉤')], [(v(m, 'foot'), '柱腳壓石')] + ([(v(m, 'lash'), '麻繩綁法')] if m == 'gd34b' else [])]
    sheet(a, f'{s}-views.jpg', rows, 2000)
    sheet(a, f'{s}-first-vs-final.jpg', [[(v(m, 'arm', 'r1'), '第一輪'), (v(m, 'arm'), '定稿（烘焙後）')], [(v(m, 'foot', 'r1'), '第一輪'), (v(m, 'foot'), '定稿')]], 2000)
# --- GD08
a = 'GD08_NoticeBoard'
sheet(a, 'GD08-vs-three-view.jpg', [[(im(REF / 'GD08/board-three-view-cand-3.png'), '三視圖（設計圖沒有畫到告示板）')], [(crop(v('gd08', 'front'), .1, .05, .9, .95), '模型正面'), (crop(v('gd08', 'side'), .14, .05, .86, .95), '側面'), (crop(v('gd08', 'back'), .1, .05, .9, .95), '背面')]], 2000)
sheet(a, 'GD08-views.jpg', [[(v('gd08', 'road'), '路上看，眼高'), (v('gd08', 'papers'), '五張舊紙')], [(v('gd08', 'close'), '紙和木板近看'), (v('gd08', 'roof'), '小瓦、脊')], [(v('gd08', 'eave'), '簷下的橫臂、簷桿、椽子（調亮）'), (v('gd08', 'foot'), '柱腳壓石')]], 2200)
sheet(a, 'GD08-first-vs-final.jpg', [[(v('gd08', 'papers', 'r1'), '第一輪'), (v('gd08', 'papers'), '定稿（烘焙後）')], [(v('gd08', 'eave', 'r1'), '第一輪'), (v('gd08', 'eave'), '定稿')]], 2000)
# --- LODs
for m, a in (('gd02', 'GD02_ForkSignpost'), ('gd34a', 'GD34a_LampPost_Straight'), ('gd34b', 'GD34b_LampPost_Leaning'), ('gd08', 'GD08_NoticeBoard')):
    sheet(a, f'{a.split("_")[0]}-lod0-lod1-lod2-nodetail.jpg', [[(crop(v(m, n, f'n{i}'), .1, .04, .9, .97), f'LOD{i}，關掉 Detail') for i in range(3)] for n in ('road',)], 2000)
