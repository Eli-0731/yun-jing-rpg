# 把幾張圖拼成一張對照圖（本機沒有 Pillow；用 Blender 內建的 numpy）。
#   blender -b --python art/source/qingxi-yards-b/contact_sheet.py -- out=<輸出.jpg> cols=2 w=900 <圖1> <圖2> …
#   每格同寬 w，高照第一張圖的比例；圖之間留 8 px 深灰縫。
import bpy, sys, os
import numpy as np
AV = sys.argv[sys.argv.index('--') + 1:]
opt = {a.split('=', 1)[0]: a.split('=', 1)[1] for a in AV if '=' in a}
paths = [a for a in AV if '=' not in a]
out, cols, W = opt['out'], int(opt.get('cols', 2)), int(opt.get('w', 900))


def load(p, w, h):
    im = bpy.data.images.load(p); im.scale(w, h)
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)


first = bpy.data.images.load(paths[0]); H = int(W * first.size[1] / first.size[0]); bpy.data.images.remove(first)
G = 8; rows = (len(paths) + cols - 1) // cols
cw, ch = cols * W + (cols - 1) * G, rows * H + (rows - 1) * G
canvas = np.full((ch, cw, 4), .08, np.float32); canvas[..., 3] = 1
for i, p in enumerate(paths):
    r, c = divmod(i, cols)
    y0 = ch - (r + 1) * H - r * G                                                # Blender 影像原點在左下
    canvas[y0:y0 + H, c * (W + G):c * (W + G) + W] = load(p, W, H)
im = bpy.data.images.new('sheet', cw, ch); im.pixels.foreach_set(canvas.ravel())
im.filepath_raw = out; im.file_format = 'JPEG'
bpy.context.scene.render.image_settings.quality = 88
im.save()
print('SHEET', out, cw, ch)
