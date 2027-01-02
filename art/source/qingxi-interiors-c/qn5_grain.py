"""Rice, beans, millet and salt for QN05, made here from scratch (no photographs, no bought scans).

  python -I art/source/qingxi-interiors-c/qn5_grain.py <out dir> [kind ...]

Every grain is laid down one by one on a small square of ground that repeats at its edges: it drops where the pile is lowest, its two ends
come to rest on what is there already. All grains of one kind are the same size (give or take 3 %). The square is then written out as
Albedo / Normal (OpenGL +Y) / ORM: colour of every single grain, its eye, its sheen, the shade between it and its neighbours.
numpy only, the same result on every run.
"""
import json
import sys
from math import pi
from pathlib import Path
import numpy as np
from PIL import Image

# kind: tile (m), length, width, height of a grain (m), layers, colours (sRGB 0-255: pale, usual, dark), eye, roughness
KIND = {
    'rice':    dict(tile=.100, size=(.0062, .0023, .0020), layers=4.6, cols=((236, 228, 208), (221, 209, 181), (196, 180, 146)), rough=.50, eye=None, seed=3),
    'soy':     dict(tile=.190, size=(.0084, .0074, .0070), layers=3.6, cols=((224, 200, 146), (207, 177, 116), (176, 140, 82)), rough=.46, eye=((116, 84, 50), .30, .11), seed=5),
    'red':     dict(tile=.150, size=(.0076, .0055, .0054), layers=3.8, cols=((126, 42, 36), (100, 29, 27), (72, 20, 20)), rough=.34, eye=((196, 172, 146), .30, .065), seed=7),
    'mung':    dict(tile=.130, size=(.0054, .0042, .0041), layers=3.8, cols=((112, 112, 50), (86, 89, 35), (58, 62, 25)), rough=.44, eye=((186, 184, 140), .24, .070), seed=9),
    'millet':  dict(tile=.120, size=(.0023, .0021, .0021), layers=3.6, cols=((232, 196, 110), (214, 170, 78), (176, 128, 52)), rough=.50, eye=((150, 104, 46), .20, .20), seed=11),
    'salt':    dict(tile=.100, size=(.0042, .0036, .0034), layers=4.2, cols=((226, 222, 212), (204, 198, 186), (166, 156, 140)), rough=.38, eye=None, seed=13),
}


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 0) ** (1 / 2.4) - .055)


def wrap_blur(a, r):
    """Gaussian blur on a square that repeats, r in pixels."""
    n = a.shape[0]
    f = np.fft.fftfreq(n)
    k = np.exp(-2 * (pi * r) ** 2 * (f[:, None] ** 2 + f[None] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * k).real


def noise(n, cells, seed, octaves=4):
    """Value noise that repeats, 0-1."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n))
    for o in range(octaves):
        a = rng.normal(size=(n, n))
        out += wrap_blur(a, n / (cells * 2 ** o) / 2.5) / np.std(wrap_blur(a, n / (cells * 2 ** o) / 2.5)) * .55 ** o
    return np.clip(.5 + out * .17, 0, 1)


def lay(H, gx, gy, sel, K, x, y, t, k):
    """One grain of half-axes k at pixel (x, y), turned by t: (height of its middle, tilt, footprint, its own half-thickness, along, across)."""
    al, ac = gx * np.cos(t) + gy * np.sin(t), -gx * np.sin(t) + gy * np.cos(t)
    u, w = al / k[0], ac / k[1]
    e = sel
    r = np.abs(u) ** e + np.abs(w) ** e
    on = r < 1
    return al, u, w, on, np.where(on, (1 - np.minimum(r, 1)) ** (1 / e), 0) * k[2]


def pour(kind, n):
    """Returns height (m), number of the grain on top, and where on that grain (along, across; -1..1) for every pixel of an n x n square."""
    K = KIND[kind]
    rng = np.random.default_rng(K['seed'])
    T, (sl, sw, sh) = K['tile'], K['size']
    e = {'salt': 3.3, 'rice': 2.3}.get(kind, 2.15)                                          # a crystal is a worn cube, a bean nearly an ellipsoid
    m = int(round(T / (sw / 9)))                                                            # first coarsely, to find where each one comes to rest
    count = int(K['layers'] * T * T / (sl * sw))
    h = np.zeros((m, m))
    R = int(np.ceil(sl / 2 / (T / m) * 1.1)) + 1
    g = np.arange(-R, R + 1)
    gx, gy = np.meshgrid(g * T / m, g * T / m, indexing='ij')
    out = []
    for c in range(count):
        k = np.array([sl, sw, sh]) / 2 * (rng.uniform(.55, 1.15, 3) if kind == 'salt' else rng.normal(1, .012, 3).clip(.97, 1.03))
        best = None
        for _ in range(14):                                                                # it rolls to where it lies lowest
            x, y, t = rng.integers(0, m), rng.integers(0, m), rng.uniform(0, 2 * pi)
            al, u, w, on, s = lay(h, gx, gy, e, K, x, y, t, k)
            under = h[np.ix_((x + g) % m, (y + g) % m)]
            f, d = on & (al > 0), on & (al <= 0)
            tilt = np.clip(((under + s)[f].max() - (under + s)[d].max()) / (k[0] * 1.1), -.8, .8) * (.75 if sl / sw > 1.4 else .30)
            z0 = (under + s - tilt * al)[on].max()
            if best is None or z0 < best[0]:
                best = (z0, x, y, t, tilt, al, on, s, under)
        z0, x, y, t, tilt, al, on, s, under = best
        z0 -= .06 * sh
        h[np.ix_((x + g) % m, (y + g) % m)] = np.where(on, np.maximum(under, z0 + tilt * al + s), under)
        out.append((x / m * n, y / m * n, t, tilt, z0, *k))
    H, I = np.zeros((n, n)), np.full((n, n), 0, int)                                          # then finely, each one where it was
    U, W = np.zeros((n, n)), np.zeros((n, n))
    R = int(np.ceil(sl / 2 / (T / n) * 1.06)) + 1
    g = np.arange(-R, R + 1)
    for c, (x, y, t, tilt, z0, *k) in enumerate(out):
        xi, yi = int(x), int(y)
        gx, gy = np.meshgrid((g + xi - x) * T / n, (g + yi - y) * T / n, indexing='ij')
        al, u, w, on, s = lay(H, gx, gy, e, K, xi, yi, t, k)
        q = np.ix_((xi + g) % n, (yi + g) % n)
        top = z0 + tilt * al + s
        hit = on & (top > H[q])
        for A, v in ((H, top), (I, np.full_like(top, c)), (U, u), (W, w)):
            A[q] = np.where(hit, v, A[q])
    H -= .75 * (wrap_blur(H, n * .09) - H.mean())                                            # the heap's own shape is the mesh's business
    free = []                                                                              # the ones nothing lies on: single grains take their picture
    seen = np.bincount(I.ravel(), minlength=count)
    for c, (x, y, t, tilt, z0, *k) in enumerate(out):
        if seen[c] > .97 * pi * k[0] * k[1] / (T / n) ** 2 and abs(tilt) < .35 and .06 * n < min(x, y) and max(x, y) < .94 * n:
            free.append([round(float(x) * T / n, 5), round(float(y) * T / n, 5), round(float(t), 3)])
    return H, I, U, W, count, free


def maps(kind, size=1024, over=2):
    K = KIND[kind]
    n = size * over
    H, I, U, W, count, free = pour(kind, n)
    rng = np.random.default_rng(K['seed'] + 100)
    px = K['tile'] / n
    sl, sw, sh = K['size']
    # ---- colour: every grain its own, darker towards the edge of its skin, its eye turned some other way on each
    pale, mid, dark = (lin(c) for c in K['cols'])
    t = rng.beta(2.2, 2.2, count + 1)
    col = np.where(t[:, None] < .5, dark + (mid - dark) * (t[:, None] * 2), mid + (pale - mid) * (t[:, None] * 2 - 1))
    odd = rng.random(count + 1)
    if kind != 'salt':
        col = np.where(odd[:, None] < .035, col * np.array([.58, .50, .44]), col)          # one in thirty has gone brown
    C = col[I]
    if kind == 'rice':                                                                       # a chalky heart, clear ends
        C = C * (1 + .16 * np.exp(-((U * 1.6) ** 2 + (W * 1.2) ** 2))[..., None])
    nz = noise(n, int(K['tile'] / sw * 2.2), K['seed'] + 1, 3)
    C = C * (.84 + .32 * nz)[..., None]
    if K['eye']:
        ec, ln, wd = K['eye']
        side = rng.uniform(-.75, .75, count + 1)[I]                                          # where the eye has come to lie; on most it is out of sight
        seen = (rng.random(count + 1) < .24)[I]
        d = np.sqrt((U / ln) ** 2 + ((W - side) / wd) ** 2)
        m = np.clip((1.12 - d) / .24, 0, 1) * seen
        C = C * (1 - m[..., None]) + lin(ec) * m[..., None]
        rim = np.clip(1 - np.abs(d - 1.25) / .25, 0, 1) * seen * .35
        C = C * (1 - rim[..., None])
    # ---- shade between the grains
    ao = np.ones((n, n))
    for r, k in ((.16, 1.6), (.40, 1.25), (.95, .85)):
        ao *= np.clip(1 - k * np.maximum(0, wrap_blur(H, r * sw / px) - H + .04 * sh) / sh, .10, 1) ** .9
    dust = noise(n, 5, K['seed'] + 2, 4)
    C = C * (.50 + .50 * ao ** .8)[..., None]                                                # the light does not get down between them
    C = C * (.88 + .24 * dust)[..., None]
    meal = np.clip((dust - .35) / .5, 0, 1)[..., None] * np.clip(1.1 - ao[..., None], 0, 1) * .16
    C = C * (1 - meal) + lin((150, 128, 96)) * meal                                         # a little dust in the hollows
    # ---- slopes
    gx, gy = ((np.roll(H, -1, a) - np.roll(H, 1, a)) / (2 * px) for a in (0, 1))
    st = np.sqrt(gx ** 2 + gy ** 2)
    k = np.minimum(1, 1.9 / np.maximum(st, 1e-9))                                            # an overhanging side would otherwise read as noise
    N = np.stack([-gx * k, -gy * k, np.ones_like(gx)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    rough = np.clip(K['rough'] + .22 * (1 - ao) + .18 * (nz - .5) + .12 * np.clip((dust - .5) * 3, 0, 1), 0, 1)

    def small(a):
        return a.reshape(size, over, size, over, -1).mean((1, 3))
    C, ao, rough, N, h = small(C), small(ao), small(rough), small(N), small(H)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    im = lambda a: np.flipud(np.swapaxes(a, 0, 1))                                          # x to the right, y up
    return dict(Albedo=im(srgb(C)), Normal=im(N * .5 + .5), ORM=im(np.concatenate([ao, rough, np.zeros_like(ao)], -1)), Height=im(h)[..., 0], tile=K['tile'], free=free)


def small(im, k, f, px=600):
    """The same square as it goes into the atlas: shrunk over its own edge, so it still repeats."""
    w = im.size[0]
    a = np.pad(np.asarray(im), ((w // 2,) * 2, (w // 2,) * 2, (0, 0)), 'wrap')
    a = np.asarray(Image.fromarray(a).resize((px * 2, px * 2), Image.LANCZOS))[px // 2:px // 2 + px, px // 2:px // 2 + px]
    if k == 'Normal':
        n = a / 127.5 - 1
        a = ((n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5) * 255 + .5).astype(np.uint8)
    np.save(f, a)


def write(kind, out, size=1024):
    m = maps(kind, size)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for k in ('Albedo', 'Normal', 'ORM'):
        im = Image.fromarray((np.clip(m[k], 0, 1) * 255 + .5).astype(np.uint8))
        im.save(out / f'{kind}_{k}.png')
        small(im, k, out / f'{kind}_{k}.npy')
    (out / f'{kind}_free.json').write_text(json.dumps(m['free']))
    print(kind, len(m['free']), 'lie free, mean sRGB', [round(float(c) * 255) for c in m['Albedo'].mean((0, 1))], 'relief mm', round(float(np.ptp(m['Height'])) * 1000, 1))


if __name__ == '__main__':
    for k in sys.argv[2:] or KIND:
        write(k, sys.argv[1])
