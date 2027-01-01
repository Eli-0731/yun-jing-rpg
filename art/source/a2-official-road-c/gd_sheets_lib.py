"""What the comparison sheets of the A2 pieces share: rows of labelled pictures, saved under art/previews/a2-official-road-c/<asset>/."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'art/previews/a2-official-road-c'
FONT = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 26)


def im(p):
    return Image.open(p).convert('RGB')


def crop(p, x0, y0, x1, y1):
    """The part of a picture between two corners, given as fractions of its width and height."""
    return p.crop((round(x0 * p.width), round(y0 * p.height), round(x1 * p.width), round(y1 * p.height)))


def sheet(asset, name, rows, w):
    """rows: lists of (picture, label); every picture of a row gets the same height, the row the width w."""
    lines = []
    for row in rows:
        ar = [p.width / p.height for p, _ in row]
        h = round((w - 6 * (len(row) - 1)) / sum(ar))
        line = Image.new('RGB', (w, h + 40), (28, 28, 28))
        d, x = ImageDraw.Draw(line), 0
        for (p, t), a in zip(row, ar):
            line.paste(p.resize((round(h * a), h), Image.LANCZOS), (x, 40))
            d.text((x + 8, 2), t, font=FONT, fill=(240, 236, 220))
            x += round(h * a) + 6
        lines.append(line)
    s, y = Image.new('RGB', (w, sum(l.height for l in lines))), 0
    for l in lines:
        s.paste(l, (0, y))
        y += l.height
    (OUT / asset).mkdir(parents=True, exist_ok=True)
    s.save(OUT / asset / name, quality=90)
    print(OUT / asset / name, s.size)
