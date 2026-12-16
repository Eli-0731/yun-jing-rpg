# 把設計圖裁切和你的渲染上下拼成一張對照圖
#   python docs/execution/2026-12-04/tools/compare.py QS01 <render_item 的輸出資料夾> v1   → 同資料夾 QS01_vs_design_v1.jpg
import sys, glob, os
from PIL import Image, ImageDraw
ID, d, tag = sys.argv[1:4]
here = os.path.dirname(os.path.abspath(__file__))
ref = Image.open(glob.glob(os.path.join(here, '..', 'refs', ID[:4] + '*.jpg'))[0]).convert('RGB')
W = 1800
ref = ref.resize((W, int(ref.height * W / ref.width)), 3)
ims = [Image.open(p).convert('RGB').resize((W // 2, W // 3), 3) for p in (os.path.join(d, f'{ID}_{n}.png') for n in ('front', 'left', 'back', 'closeup')) if os.path.exists(p)]
rows = (len(ims) + 1) // 2
c = Image.new('RGB', (W, ref.height + 12 + rows * (W // 3)), (20, 20, 20))
c.paste(ref, (0, 0))
for i, im in enumerate(ims):
    c.paste(im, ((i % 2) * (W // 2), ref.height + 12 + i // 2 * (W // 3)))
o = os.path.join(d, f'{ID}_vs_design_{tag}.jpg')
c.save(o, quality=88)
print(o)
