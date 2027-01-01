# 把 tex_src/*.png 變成四邊接得起來的底圖 → tex_src/tile/*.jpg（材質用這一份；原圖留著）。
#   做法：圖和「錯開半張的自己」用破碎的邊界拼起來，先上下、再左右；不鏡射、不模糊。木紋類的邊界順著纖維走。
#   blender -b -P make_tile.py -- [名稱,名稱]
import bpy, os, sys
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex_src'); O = os.path.join(D, 'tile'); os.makedirs(O, exist_ok=True); A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
GRAIN = ('wood_brown', 'wood_grey', 'wood_redpaint', 'bamboo', 'leaf_dry', 'log_old', 'thatch_old'); SKIP = ('wood_end', 'glaze_jar')


def noise(n, cx, cy, seed):
    """可循環的雜訊（n×n），格子 cx×cy，疊四層。"""
    r = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); a = 1.
    for k in range(4):
        gx, gy = min(cx << k, n), min(cy << k, n); g = r.random((gy, gx), np.float32); X, Y = np.arange(n) / n * gx, np.arange(n) / n * gy; i, j = X.astype(int), Y.astype(int); f, h = X - i, (Y - j)[:, None]; f, h = f * f * (3 - 2 * f), h * h * (3 - 2 * h)
        t = g[np.ix_(j % gy, i % gx)] * (1 - f) + g[np.ix_(j % gy, (i + 1) % gx)] * f; b = g[np.ix_((j + 1) % gy, i % gx)] * (1 - f) + g[np.ix_((j + 1) % gy, (i + 1) % gx)] * f; o += (t * (1 - h) + b * h) * a; a *= .6
    return (o - o.min()) / (o.max() - o.min())
def flat(p):
    """大範圍的明暗拉平（左右上下差太多時接起來會看得出一格一格）。"""
    n = p.shape[0]; F = np.fft.rfft2(p.mean(2)); y, x = np.fft.fftfreq(n)[:, None] * n, np.fft.rfftfreq(n)[None] * n; low = np.fft.irfft2(F * np.exp(-(x * x + y * y) / (2 * 1.6 ** 2)), (n, n)); return p * (1 + .75 * (p.mean() / np.maximum(low, .02) - 1))[..., None]
for f in sorted(os.listdir(D)):
    k, e = os.path.splitext(f)
    if e != '.png' or (A and k not in A[0].split(',')): continue
    im = bpy.data.images.load(os.path.join(D, f)); w, h = im.size; p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p); p = p.reshape(h, w, 4)[:, :, :3]; n = min(w, h, 1254); p = p[:n, :n]
    if k not in SKIP:
        p = flat(p); g = k in GRAIN
        for ax in (0, 1):                                                             # 先上下、再左右；左右那次多錯開三成高度，同一個木節不會並排出現
            d = np.abs(np.arange(n) / n - .5) * 2; d = d[None, :] if ax else d[:, None]; q = noise(n, 26 if g else 9, 3 if g else 9, 5 + ax); t = np.clip((d + (q - .5) * .26 - .82) / .040, 0, 1)[..., None]; p = p * (1 - t) + (np.roll(p, (int(n * .31), n // 2), (0, 1)) if ax else np.roll(p, n // 2, 0)) * t
    o = bpy.data.images.new(k, n, n); o.colorspace_settings.name = im.colorspace_settings.name; o.pixels.foreach_set(np.dstack([np.clip(p, 0, 1), np.ones((n, n), np.float32)]).astype(np.float32).ravel()); s = bpy.context.scene.render.image_settings; s.file_format = 'JPEG'; s.quality = 95; o.filepath_raw = os.path.join(O, k + '.jpg'); o.file_format = 'JPEG'; o.save(quality=95); print('TILE', k, n, flush=True); bpy.data.images.remove(im); bpy.data.images.remove(o)
