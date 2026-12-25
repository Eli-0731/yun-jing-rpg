"""Comparison sheets of GD06a-c from the gd_view.py renders.  python gd_sheets_gd06.py <render root> <S1 crop>
render root holds gd06a|b|c/<tag>: fin (baked LOD0), r1 (the first round), v1fin (the version before this one), n0 / n1 / n2 (LOD0-2 without Detail_*), and gd06_set/fin (the three on one road)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R, S1 = Path(sys.argv[1]), Path(sys.argv[2])
ROOT = Path(__file__).resolve().parents[3]
P, REF = ROOT / 'art/previews/a2-official-road-c', ROOT / 'art/references/GD06'
F = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 26)
im = lambda p: Image.open(p).convert('RGB')
v = lambda m, n, t='fin': im(R / m / t / f'{n}.png')


def sheet(folder, name, rows, w):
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
    (P / folder).mkdir(parents=True, exist_ok=True)
    s.save(P / folder / name, quality=90)
    print(P / folder / name, s.size)


def crop(p, x0, y0, x1, y1):
    return p.crop((round(x0 * p.width), round(y0 * p.height), round(x1 * p.width), round(y1 * p.height)))


s1 = im(S1)
s1 = s1.crop((0, 250, 1200, 926))
sheet('.', 'GD06-vs-S1.jpg', [[(s1, '設計圖 S1（夕陽光）'), (crop(v('gd06_set', 'roadS1'), 0, .06, 1, .98), '模型三款接在一起，低斜的暖光')],
                              [(crop(v('gd06_set', 'road'), 0, .05, 1, .97), '模型，眼高、白天光（板車 VG05 只用來對輪距）'), (crop(v('gd06_set', 'high'), 0, .02, 1, .86), '斜上方：近的是完整款，中間只剩幾塊，遠的是壓碎款')]], 2200)
PIECES = (('gd06a', 'GD06a_Paving_Whole', 'slabs-a-cand-2.png', (20, 10, 665, 1010)), ('gd06b', 'GD06b_Paving_Remains', 'slabs-b-cand-1.png', (20, 10, 525, 1010)), ('gd06c', 'GD06c_Paving_Crushed', 'slabs-c-cand-1.png', (15, 10, 615, 1010)))
for m, a, ref, box in PIECES:
    s = a[:5]
    e = .05 if m == 'gd06c' else 0                                # the widest of the three
    plan = crop(v(m, 'plan'), .20 - e, .12, .80 + e, .88)
    sheet(a, f'{s}-vs-three-view.jpg', [[(im(REF / ref).crop(box), '三視圖（上面看）'), (plan, '模型（上面看）'), (crop(v(m, 'walk'), .22 - 2 * e, .10, .78 + 2 * e, .98), '模型，站著看')]], 2000)
    sheet(a, f'{s}-views.jpg', [[(v(m, 'joint'), '石縫近看'), (v(m, 'edge'), '沿著車轍看' if m == 'gd06c' else '邊緣近看')], [(v(m, 'low'), '貼地看，石板高出路面約 5 公分')]], 2000)
    sheet(a, f'{s}-first-vs-final.jpg', [[(crop(v(m, 'walk', t), .15, .10, .85, .98), n) for t, n in (('r1', '第一輪'), ('v1fin', '上一版'), ('fin', '這一版（烘焙後）'))],
                                        [(v(m, 'joint', t), n) for t, n in (('r1', '第一輪'), ('v1fin', '上一版'), ('fin', '這一版，石縫近看'))]], 2400)
    sheet(a, f'{s}-lod0-lod1-lod2-nodetail.jpg', [[(crop(v(m, 'walk', f'n{i}'), .15, .10, .85, .98), f'LOD{i}，關掉 Detail') for i in range(3)]], 2000)
u = lambda a, n: im(P / 'unity' / a / f'{a}-{n}.png')
if (P / 'unity' / PIECES[0][1]).is_dir():
    sheet('.', 'GD06-unity.jpg', [[(u(a, n), f'{a[:5]} {t}') for _, a, _, _ in PIECES] for n, t in (('eye-walk', 'Unity 眼高 1.6 m'), ('eye-near', 'Unity 近看'))], 2200)
