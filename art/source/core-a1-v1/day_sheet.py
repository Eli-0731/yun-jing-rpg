import sys, glob, os
from PIL import Image
n = sys.argv[1]; ok = [a + b for a in ('front', 'back', 'left', 'right') for b in ('', '_close')]
fs = [f'up/{n}_{k}.png' for k in ok if os.path.exists(f'up/{n}_{k}.png')]
w, h = 900, 611; c = Image.new('RGB', (w * min(2, len(fs)), h * ((len(fs) + 1) // 2)))
for i, f in enumerate(fs): c.paste(Image.open(f).convert('RGB').resize((w, h)), (i % 2 * w, i // 2 * h))
c.save(f'up/{n}.jpg', quality=90)
