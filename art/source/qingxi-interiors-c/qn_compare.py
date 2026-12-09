"""Put a chosen three-view on top of the render_item.py renders (front, left, back, close-up) for one round.

  python art/source/qingxi-interiors-c/qn_compare.py <three-view.png> <render_item output dir> <ID> <round tag> [<out dir>]

Same idea as docs/execution/2026-12-04/tools/compare.py, which looks for a design-sheet crop instead; the QN items
have no design sheet, their reference is the three-view picked in art/references/<ID>/prompt.txt.
"""
import os
import sys
from PIL import Image

ref_p, d, ID, tag = sys.argv[1:5]
out_dir = sys.argv[5] if len(sys.argv) > 5 else d
W = 1800
ref = Image.open(ref_p).convert('RGB')
ref = ref.resize((W, int(ref.height * W / ref.width)), Image.LANCZOS)
ims = [Image.open(p).convert('RGB').resize((W // 2, W // 3), Image.LANCZOS)
       for p in (os.path.join(d, f'{ID}_{n}.png') for n in ('front', 'left', 'back', 'closeup')) if os.path.exists(p)]
rows = (len(ims) + 1) // 2
c = Image.new('RGB', (W, ref.height + 12 + rows * (W // 3)), (20, 20, 20))
c.paste(ref, (0, 0))
for i, im in enumerate(ims):
    c.paste(im, ((i % 2) * (W // 2), ref.height + 12 + i // 2 * (W // 3)))
os.makedirs(out_dir, exist_ok=True)
o = os.path.join(out_dir, f'{ID}_vs_threeview_{tag}.jpg')
c.save(o, quality=88)
print(o)
