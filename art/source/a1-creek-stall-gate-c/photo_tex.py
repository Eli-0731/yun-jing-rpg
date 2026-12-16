"""Photo-scanned texture laid over the kit's procedural materials (village-houses-b; nothing there is changed), for DK01, MS04, GT01 v002.

The photos are ambientCG 2K-JPG sets (CC0), kept OUTSIDE the repo in workspaces/tooling/textures/<set>/ (or $YC_PHOTO_TEX), the same
folder the yard props (a1-yard-props-c) use. Download a missing set from https://ambientcg.com/view?id=<set> before rebuilding.

The kit colour, moss, damp, grime and wear are kept: the photo only adds its own light / dark changes (photo / its mean, contrast-scaled,
multiplied into the colour), its roughness changes and its height as an extra bump. So the asset keeps its tuned colours and the kit's
weathering, and gains the photo's real fibre, checks and pores.

photo_wood: the photo is laid along each part's grain axis (world-space gA / gB / gC that every kit part carries), so the photo's grain
(horizontal in the image) follows each board, beam and post. A side face takes (along, across) from whichever cross axis lies in it;
end grain (faces across the grain) keeps the kit's rings and gets little of the photo.
photo_stone: box-projected on world position (stone has no grain).
"""
import os
from pathlib import Path
import bpy
import numpy as np
import ti_mats as tm

PHOTO_DIR = Path(os.environ.get('YC_PHOTO_TEX') or Path(__file__).resolve().parents[4] / 'tooling' / 'textures')
_MEANS = {}
USED = set()          # sets used by this build (the README lists them)


def _image(set_id, kind, colour=True):
    p = PHOTO_DIR / set_id / f'{set_id}_2K-JPG_{kind}.jpg'
    if not p.exists():
        raise FileNotFoundError(f'{p} missing: photo-scanned texture ambientCG {set_id} (CC0), 2K-JPG, from https://ambientcg.com/view?id={set_id}')
    im = bpy.data.images.load(str(p), check_existing=True)
    if not colour: im.colorspace_settings.name = 'Non-Color'
    if im.name not in _MEANS:
        a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a)
        a = a.reshape(-1, 4)[:, :3]
        if colour:   # a byte image's pixels are its sRGB values; the texture node gives linear ones
            a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
        _MEANS[im.name] = a.mean(0)
    USED.add(set_id)
    return im, _MEANS[im.name]


def _tex(g, im, vec, box=False, blend=.3):
    nd = g.node('ShaderNodeTexImage', interpolation='Linear')
    if box: nd.projection = 'BOX'; nd.projection_blend = blend
    nd.image = im; g.link(vec, nd.inputs['Vector'])
    return nd.outputs['Color']


def _ratio(g, c, mean, contrast, sat=1.):
    """photo / its mean, contrast-scaled around 1: the photo's own light and dark (and part of its hue) changes, without its overall colour."""
    r = g.vmath('MULTIPLY', c, tuple(1. / max(x, 1e-3) for x in mean))
    r = g.vmath('ADD', g.vmath('MULTIPLY', g.vmath('SUBTRACT', r, (1., 1., 1.)), (contrast,) * 3), (1., 1., 1.))
    r = g.vmath('MAXIMUM', r, (0., 0., 0.))
    if sat < 1.:
        nd = g.node('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.link(r, nd.inputs[0]); nd.inputs[1].default_value = (.2126, .7152, .0722)
        r = g.mix(sat, nd.outputs['Value'], r)
    return r


def _outs(g):
    color_in = g.n['OUT_COLOR'].inputs[0]; rough_in = g.n['OUT_ROUGH'].inputs[0]
    bsdf = next(n for n in g.n if n.type == 'BSDF_PRINCIPLED'); nin = bsdf.inputs['Normal']
    return color_in, color_in.links[0].from_socket, rough_in, rough_in.links[0].from_socket, nin


def _apply(g, ratio, r_map, r_mean, h_map, contrast_fac, rough, bump, bump_dist):
    color_in, color, rough_in, rgh, nin = _outs(g)
    if contrast_fac is not None:       # fade the photo out (ratio -> 1) where contrast_fac is 0
        ratio = g.mix(contrast_fac, (1., 1., 1.), ratio)
    g.link(g.vmath('MULTIPLY', color, ratio), color_in)
    rr = g.math('ADD', 1., g.math('MULTIPLY', g.math('SUBTRACT', g.math('MULTIPLY', r_map, 1. / max(float(r_mean[0]), 1e-3)), 1.), rough))
    g.link(g.math('MINIMUM', g.math('MULTIPLY', rgh, rr), 1.), rough_in)
    h = h_map if contrast_fac is None else g.math('MULTIPLY', h_map, contrast_fac)
    prev = nin.links[0].from_socket if nin.links else None
    g.link(g.bump(h, bump, bump_dist, normal=prev), nin)


def _sep(g, v):
    s = g.node('ShaderNodeSeparateXYZ'); g.link(v, s.inputs[0]); return s.outputs['X'], s.outputs['Y'], s.outputs['Z']


def _vec2(g, a, b):
    c = g.node('ShaderNodeCombineXYZ'); g.link(a, c.inputs[0]); g.link(b, c.inputs[1]); return c.outputs[0]


def photo_wood(m, set_id, along=1.6, across=.5, contrast=1., sat=.5, rough=.5, bump=.5, bump_dist=.003, end=.25):
    """Lay a photo-scanned wood over a kit wood material, along each part's grain. along / across: metres one photo covers along and
    across the grain (across < along stretches the fibre, e.g. for bamboo skin). end: how much of the photo end-grain faces keep."""
    g = tm.G(m)
    P = g.geo('Position'); N = g.geo('Normal'); r = g.attr('part_rand', 'Fac')
    gA, gB, gC = g.attr('gA'), g.attr('gB'), g.attr('gC')
    u = g.math('ADD', g.math('MULTIPLY', g.vmath('DOT_PRODUCT', P, gA), 1. / along), g.math('MULTIPLY', r, 7.3))     # per-part offset
    v = g.math('ADD', g.math('MULTIPLY', g.vmath('DOT_PRODUCT', P, gB), 1. / across), g.math('MULTIPLY', r, 3.1))
    w = g.math('ADD', g.math('MULTIPLY', g.vmath('DOT_PRODUCT', P, gC), 1. / across), g.math('MULTIPLY', r, 5.9))
    nb = g.math('ABSOLUTE', g.vmath('DOT_PRODUCT', N, gB)); nc = g.math('ABSOLUTE', g.vmath('DOT_PRODUCT', N, gC))
    pick = g.maprange(g.math('SUBTRACT', nb, nc), -.2, .2)            # 1: the face lies across gB -> use (u, w); 0: use (u, v)
    endm = g.maprange(g.math('ABSOLUTE', g.vmath('DOT_PRODUCT', N, gA)), .55, .85)
    keep = g.math('SUBTRACT', 1., g.math('MULTIPLY', endm, 1. - end))
    uv_v, uv_w = _vec2(g, u, v), _vec2(g, u, w)

    def look(kind, colour):
        im, mean = _image(set_id, kind, colour)
        a, b = _tex(g, im, uv_v), _tex(g, im, uv_w)
        return (g.mix(pick, a, b) if colour else g.math('ADD', g.math('MULTIPLY', a, g.math('SUBTRACT', 1., pick)), g.math('MULTIPLY', b, pick))), mean
    c, mean = look('Color', True)
    rmap, rmean = look('Roughness', False)
    hmap, _ = look('Displacement', False)
    _apply(g, _ratio(g, c, mean, contrast, sat), rmap, rmean, hmap, keep, rough, bump, bump_dist)
    return m


def photo_stone(m, set_id, tile, contrast=1., sat=.4, rough=.6, bump=.6, bump_dist=.004, seed=(0., 0., 0.)):
    """Lay a photo-scanned stone over a kit stone material (cr_mats.stone), box-projected on world position; tile = metres per photo."""
    g = tm.G(m)
    vec = g.vmath('MULTIPLY', g.vmath('ADD', g.geo('Position'), seed), (1. / tile,) * 3)
    im, mean = _image(set_id, 'Color'); c = _tex(g, im, vec, box=True)
    rim, rmean = _image(set_id, 'Roughness', False); rmap = _tex(g, rim, vec, box=True)
    him, _ = _image(set_id, 'Displacement', False); hmap = _tex(g, him, vec, box=True)
    _apply(g, _ratio(g, c, mean, contrast, sat), _sep(g, rmap)[0], rmean, _sep(g, hmap)[0], None, rough, bump, bump_dist)
    return m
