"""Comparison sheets of GD22 from the gd_view.py renders.  python gd_sheets.py <render root> <T1 crop> <T2> <out dir>
render root holds f0 (all views, LOD0), f0n / f1n / f2n (LOD0-2 without Detail_*)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R, T1, T2, OUT = (Path(a) for a in sys.argv[1:5])
ROOT = Path(__file__).resolve().parents[3]
F = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 26)


def im(p):
    return Image.open(p).convert('RGB')


def sheet(name, rows, w):
    """rows: lists of (picture, label); every picture of a row gets the same height, the row the width w."""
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
    s.save(OUT / name, quality=90)
    print(OUT / name, s.size)


v = lambda n, d='f0': im(R / d / f'{n}.png')
sheet('GD22-vs-T1.jpg', [[(im(T1), '設計圖 T1'), (v('T1warm'), '模型，同角度、低斜的暖光')], [(v('T1'), '模型，同角度、白天光')]], 2200)
sheet('GD22-vs-T2.jpg', [[(im(T2), '設計圖 T2'), (v('inside'), '模型，從亭子裡往外看（茶桌、茶爐由 John 做）')]], 2200)
tv = im(ROOT / 'art/references/GD22/pavilion-three-view-cand-3.png').crop((0, 310, 960, 740))
sheet('GD22-vs-three-view.jpg', [[(tv, '三視圖（正面、側面）')], [(v('front'), '模型正面'), (v('side'), '模型側面')]], 2000)
sheet('GD22-views.jpg', [[(v('roof'), '屋頂'), (v('corner'), '簷角（調亮）')], [(v('under'), '抬頭看屋架（調亮）'), (v('blind'), '捲起的竹簾（調亮）')],
                         [(v('foot'), '柱腳、石台基'), (v('bench'), '長凳')], [(v('floor'), '從正面踏石看地面'), (v('far'), '15 公尺外、眼高')]], 2200)
c = lambda p: p.crop((250, 130, 1250, 800))
sheet('GD22-lod0-vs-lod1-nodetail.jpg', [[(c(v(n, 'f0n')), 'LOD0，關掉 Detail'), (c(v(n, 'f1n')), 'LOD1，關掉 Detail'), (c(v(n, 'f2n')), 'LOD2')] for n in ('far', 'front')], 2400)
