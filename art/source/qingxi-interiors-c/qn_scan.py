"""Scanned CC0 surface sets (ambientCG, 2K JPG) for the batch-two props, kept outside the repo like Wood060:
<YC_PHOTO_TEX or workspaces/tooling/textures>/<Asset>/<Asset>_2K-JPG_<Map>.jpg

  Bricks058   old blue-grey brick (the stove), each modelled brick samples one brick of the scan (brick_cells)
  Plaster007  old lime plaster (the patches left on the stove)
  Bark012     bark (the firewood), TreeEnd002 a sawn log end (the firewood ends)
  Rope001     twisted rope (firewood ties, Bench_D)
  Metal047B   dirty old copper (the big kettle)
  Bamboo002C  old bamboo (Teapot_A handle, Tray_A)

Every set is used for colour, roughness and height (a bump from the Displacement map, not the normal map, so box-projected
and UV-mapped uses bake the same way). The source maps are only read while baking; the exported atlases carry the result.
"""
from pathlib import Path
import os
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
TEX = Path(os.environ.get('YC_PHOTO_TEX') or ROOT.parent / 'tooling' / 'textures')


def image(asset, key):
    path = TEX / asset / f'{asset}_2K-JPG_{key}.jpg'
    im = bpy.data.images.load(str(path), check_existing=True)
    im.colorspace_settings.name = 'sRGB' if key == 'Color' else 'Non-Color'
    return im


def uv_vec(N, L, uv='GrainUV', scale=(1.0, 1.0), offset=(0.0, 0.0), swap=False):
    """UV map -> (optional u/v swap) -> scale and offset. swap puts the map's 'along' (u) on the image's v."""
    n = N.new('ShaderNodeUVMap'); n.uv_map = uv
    vec = n.outputs['UV']
    if swap:
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(vec, sp.inputs['Vector'])
        cb = N.new('ShaderNodeCombineXYZ')
        L.new(sp.outputs['Y'], cb.inputs['X']); L.new(sp.outputs['X'], cb.inputs['Y'])
        vec = cb.outputs['Vector']
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale[0], scale[1], 1.0)
    mp.inputs['Location'].default_value = (offset[0], offset[1], 0.0)
    L.new(vec, mp.inputs['Vector'])
    return mp.outputs['Vector']


def box_vec(N, L, tile_m, offset=(0.0, 0.0, 0.0)):
    """Object coordinates in tiles (one tile = tile_m metres) for BOX-projected image textures."""
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0 / tile_m,) * 3
    mp.inputs['Location'].default_value = offset
    L.new(tc, mp.inputs['Vector'])
    return mp.outputs['Vector']


def tex(N, L, asset, key, vec, box=False, blend=0.25):
    t = N.new('ShaderNodeTexImage')
    t.image = image(asset, key)
    if box:
        t.projection = 'BOX'
        t.projection_blend = blend
    L.new(vec, t.inputs['Vector'])
    return t


def pbr(N, L, asset, vec, box=False, blend=0.25, keys=('Color', 'Roughness', 'Displacement')):
    """{'Color': colour socket, 'Roughness': fac socket, 'Displacement': fac socket, ...} for the set."""
    out = {}
    for k in keys:
        t = tex(N, L, asset, k, vec, box=box, blend=blend)
        out[k] = t.outputs['Color'] if k == 'Color' else t.outputs['Color']
    return out


def huesat(N, L, col, hue=0.5, sat=1.0, val=1.0):
    n = N.new('ShaderNodeHueSaturation')
    n.inputs['Hue'].default_value = hue
    n.inputs['Saturation'].default_value = sat
    n.inputs['Value'].default_value = val
    L.new(col, n.inputs['Color'])
    return n.outputs['Color']


def to_fac(N, L, col):
    s = N.new('ShaderNodeSeparateColor'); L.new(col, s.inputs['Color'])
    return s.outputs[0]


def brick_cells(asset='Bricks058'):
    """The single bricks of a running-bond scan, as (u0, v0, u1, v1) rectangles inside their mortar, found from the
    Displacement map: mortar courses are the low rows, head joints the low columns inside each course."""
    im = image(asset, 'Displacement')
    w, h = im.size
    p = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, 0]
    row = p.mean(1)
    low = row < np.percentile(row, 22)
    mids, s = [], None
    for i, v in enumerate(low):
        if v and s is None:
            s = i
        if not v and s is not None:
            mids.append((s + i) // 2); s = None
    if s is not None:
        mids.append((s + h) // 2)
    cells = []
    for a, b in zip(mids, mids[1:]):
        y0, y1 = a + 16, b - 16
        if y1 - y0 < 40:
            continue
        col = p[y0:y1].mean(0)
        lo = col < min(np.percentile(col, 12), col.mean() - 0.08)
        js, s = [], None
        for i, v in enumerate(lo):
            if v and s is None:
                s = i
            if not v and s is not None:
                js.append((s + i) // 2); s = None
        clean = []
        for j in js:   # drop spurious dips inside a brick (a real brick is ~500 px long)
            if not clean or j - clean[-1] > 300:
                clean.append(j)
        for x0, x1 in zip(clean, clean[1:]):
            if x1 - x0 > 380:
                cells.append(((x0 + 16) / w, y0 / h, (x1 - 16) / w, y1 / h))
    return cells


def log_end_disk(asset='TreeEnd002'):
    """(u, v, radius) of the sawn disk in a log-end scan, from its Opacity map; the radius is the smallest reach of the
    disk from its centre (so a mapped cap never samples the cut-out background)."""
    im = image(asset, 'Opacity')
    w, h = im.size
    p = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, 0] > 0.5
    ys, xs = np.nonzero(p)
    cx, cy = xs.mean(), ys.mean()
    r = []
    for a in np.linspace(0, 2 * np.pi, 72, endpoint=False):
        dx, dy = np.cos(a), np.sin(a)
        k = 0
        while True:
            x, y = int(cx + dx * k), int(cy + dy * k)
            if not (0 <= x < w and 0 <= y < h) or not p[y, x]:
                break
            k += 2
        r.append(k)
    return cx / w, cy / h, min(r) / w
