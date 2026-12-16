"""Concept art beside the model, row by row (VH05, FG01; VH04 has its own vs_vh04.py).

  uv run --no-project --with pillow python art/source/village-houses-b/vs_concept.py <out.jpg> <left.png>::<caption> <right.png>::<caption> [<left>::<cap> <right>::<cap> ...]
Each pair becomes one row: the concept crop (art/references/<ID>/) on the left, a review render on the right, both scaled to the same height.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
items = [a.split('::', 1) for a in sys.argv[2:]]
assert len(items) % 2 == 0, 'pairs of <image>::<caption>'
F = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 26)
H = 600
rows = []
for (pa, ta), (pb, tb) in zip(items[::2], items[1::2]):
    a, b = Image.open(pa).convert('RGB'), Image.open(pb).convert('RGB')
    a = a.resize((int(a.width * H / a.height), H), Image.LANCZOS)
    b = b.resize((int(b.width * H / b.height), H), Image.LANCZOS)
    rows.append((a, b, ta, tb))
W = max(a.width + b.width for a, b, _, _ in rows) + 60
sheet = Image.new('RGB', (W, len(rows) * (H + 70) + 20), (236, 236, 232))
d = ImageDraw.Draw(sheet)
y = 10
for a, b, ta, tb in rows:
    d.text((20, y), ta, fill=(30, 30, 30), font=F)
    d.text((40 + a.width, y), tb, fill=(30, 30, 30), font=F)
    sheet.paste(a, (20, y + 44)); sheet.paste(b, (40 + a.width, y + 44))
    y += H + 70
sheet.save(out, quality=90)
print('VS', out, sheet.size)
