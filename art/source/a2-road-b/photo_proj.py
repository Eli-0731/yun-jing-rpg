"""photo_proj.py：把放大重畫的參考圖（art/references/<件>/hi/*.png，正交、白底）當成掃描照片，投到雕好的高模上。
青苔、地衣的位置從圖上分出來（mask），雕刻時真的長出厚度，顏色和起伏才對得上；每個方向一張圖，照面的朝向接起來。
單位公尺；圖上座標用像素、y 從上往下。不需要 bpy 的部分可以單獨跑：python photo_proj.py <圖> <輸出> 看分出來的遮罩。"""
import os, sys, numpy as np
import OpenImageIO as oi
from OpenImageIO import ImageBuf, ROI
F = np.float32
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def read(p): a = ImageBuf(p).get_pixels(oi.FLOAT); return a[..., :3].astype(F)
def write(a, p):
    a = np.ascontiguousarray(np.clip(a, 0, 1).astype(F)); a = a[..., None] if a.ndim == 2 else a; b = ImageBuf(oi.ImageSpec(a.shape[1], a.shape[0], a.shape[2], oi.FLOAT)); b.set_pixels(ROI(), a); b.set_write_format(oi.UINT8); b.write(p)
def box(a, r, it=2):
    """方框模糊跑兩次，接近高斯。"""
    for _ in range(it):
        for ax in (0, 1):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'); c = np.cumsum(p, ax, dtype=np.float64); n = a.shape[ax]; a = ((np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, np.arange(0, n), ax)) / (2 * r + 1)).astype(F)
    return a


def inside(a):
    """物件的輪廓：白底扣掉。"""
    w = (a.min(2) > .925).astype(F); return box(w, 2, 1) < .5
def fill(a, k):
    """k 為假的地方用附近的顏色補滿（一層一層縮小再放回來），投影到輪廓邊才不會沾到白底。"""
    W = [k.astype(F)]; C = [a * W[0][..., None]]
    while min(C[-1].shape[:2]) > 2:
        c, w = C[-1], W[-1]; h, q = (c.shape[0] + 1) // 2 * 2, (c.shape[1] + 1) // 2 * 2; c = np.pad(c, ((0, h - c.shape[0]), (0, q - c.shape[1]), (0, 0)), mode='edge'); w = np.pad(w, ((0, h - w.shape[0]), (0, q - w.shape[1])), mode='edge'); f = lambda x: x.reshape(h // 2, 2, q // 2, 2, *x.shape[2:]).sum((1, 3)); c, w = f(c), f(w); s = np.minimum(w, 1) / np.maximum(w, 1e-6); C.append(c * s[..., None]); W.append(np.minimum(w, 1))
    o = C[-1] / np.maximum(W[-1], 1e-6)[..., None]
    for c, w in zip(C[-2::-1], W[-2::-1]): u = np.repeat(np.repeat(o, 2, 0), 2, 1)[:c.shape[0], :c.shape[1]]; o = c + u * (1 - w)[..., None]
    return o


def moss_mask(a): r, g, b = a[..., 0], a[..., 1], a[..., 2]; m = a.max(2); q = (np.minimum(r, g) - b) / (m + .06); return sm(q, .30, .50) * sm(g - r * .84, 0, .05)
def lichen_mask(a): r, g, b = a[..., 0], a[..., 1], a[..., 2]; m, n = a.max(2), a.min(2); return sm(n, .36, .50) * sm(g - r, -.035, -.008) * (1 - sm((m - n) / (m + .02), .22, .34)) * sm(g - b, .02, .05)      # 灰綠白：紅綠一樣多、藍少一點、夠亮


class View:
    """一個方向的圖。U、V＝(x, y, z 的係數, 常數)：px = P·U、py = P·V；d＝這張圖看得到的面朝哪（單位向量）。
    cf＝(名字, 函數 P→(n, 3) 座標)：不照直線投影，改用自己算的座標（例：沿著圓弧的長度），存成頂點上的向量屬性。full＝整張都是材質，沒有白底。clean＝不從這張圖分青苔、地衣。"""
    def __init__(s, file, U, V, d=(0, -1, 0), cf=None, full=False, clean=False):
        s.file = file; s.U, s.V = np.array(U, float), np.array(V, float); s.d = np.array(d, float) / np.linalg.norm(d); a = read(file); s.h, s.w = a.shape[:2]; k = np.ones(a.shape[:2], bool) if full else inside(a); s.k = k; s.a = a if full else fill(a, box((~k).astype(F), 3, 1) < .02); s.cf = cf; s.clean = clean; s.tint = False
        m = moss_mask(a) * k * (not clean); l = lichen_mask(a) * k * (1 - box(m, 2, 1)) * (not clean); s.lum = s.a @ np.array((.3, .59, .11), F); hp = s.lum - box(s.lum, 14)
        s.M = {'mo': box(sm(box(m, 5), .22, .60) * .75 + .25 * box(m, 1, 1), 1, 1), 'mw': sm(box(m, 16), .10, .75), 'li': sm(box(l, 3), .22, .50), 'hp': box(hp, 1, 1), 'in': box(k.astype(F), 1, 1)}
    def uv(s, P): P = s.cf[1](P) if s.cf else P; return P @ s.U[:3] + s.U[3], P @ s.V[:3] + s.V[3]
    def samp(s, k, P):
        A = s.a if k == 'rgb' else s.M[k]; x, y = s.uv(P)
        if s.cf or s.clean: x, y = [q - np.floor(q / (2 * n)) * 2 * n for q, n in ((x, s.w), (y, s.h))]; x, y = np.minimum(x, 2 * s.w - x), np.minimum(y, 2 * s.h - y)
        x, y = np.clip(x - .5, 0, s.w - 1.001), np.clip(y - .5, 0, s.h - 1.001); i, j = np.floor(y).astype(int), np.floor(x).astype(int); f, g = (y - i).astype(F), (x - j).astype(F)
        if A.ndim == 3: f, g = f[:, None], g[:, None]
        return (A[i, j] * (1 - f) + A[i + 1, j] * f) * (1 - g) + (A[i, j + 1] * (1 - f) + A[i + 1, j + 1] * f) * g


def blend(vs, W, k, P):
    """W＝每張圖的權重（n×張數）。"""
    o = 0.
    for v, w in zip(vs, W.T):
        q = w > 1e-4; r = np.zeros((len(P), 3) if k == 'rgb' else len(P), F); r[q] = v.samp(k, P[q]); o = o + r * (w[:, None] if k == 'rgb' else w)
    return o


def cached(v, f):
    """補滿白底的圖存一份給 Blender 讀；好幾個程式同時跑時，先寫暫存檔再換名字，才不會讀到寫一半的。"""
    if os.path.exists(f) and os.path.getmtime(f) > max(os.path.getmtime(v.file), os.path.getmtime(__file__)) and not v.tint: return
    t = f[:-4] + '_%d.png' % os.getpid(); write(v.a, t)
    try: os.replace(t, f)
    except OSError: os.remove(t)


def match(v, box_v, ref, box_r):
    """把 v 的顏色調成跟 ref 一樣（比兩塊區域的中位數）。box＝(x0, y0, x1, y1) 像素。"""
    q = lambda w, b: np.median(w.a[b[1]:b[3], b[0]:b[2]].reshape(-1, 3), 0); g = q(ref, box_r) / q(v, box_v); v.a = np.clip(v.a * g.astype(F), 0, 1); v.tint = True; print('MATCH', os.path.basename(v.file), g.round(3), flush=True); return v


def delight(v, y0, y1, amt=.85):
    """把圓柱、斜面自己的明暗攤平：一直行一直行量石頭的中位亮度，往整塊的中位數拉。大塊污漬、青苔不動。"""
    l = np.where(v.k & (v.M['mo'] < .25), v.lum, np.nan)[y0:y1]; ok = np.isfinite(l).sum(0) > 30; x = np.arange(v.w); c = np.full(v.w, np.nan)
    with np.errstate(all='ignore'): c[ok] = np.nanmedian(l[:, ok], 0)
    m = np.nanmedian(l); c = np.interp(x, x[ok], c[ok]); c = box(c[:, None].astype(F), 9, 2)[:, 0]; g = np.clip((m / c) ** amt, .72, 1.45); y = np.arange(v.h); r = sm(y, y0 - 8, y0 + 8) * (1 - sm(y, y1 - 8, y1 + 8)); v.a = np.clip(v.a * (1 + (g[None, :] - 1) * r[:, None])[..., None].astype(F), 0, 1); v.tint = True; return v


# ---------- Blender 材質 ----------
def node_mat(name, vs, cache, attrs=('w0', 'w1', 'w2', 'w3'), gain=(1, 1, 1), sat=1., bump=1., dist=.0035, rough=(.86, .99), detail=None, extra=None):
    """各張圖照頂點上的權重（w0…）混起來當底色；凹凸用同一張圖的明暗。extra(N, L, c, h, M)→(c, h)：再疊的東西。cache＝放補滿白底的圖。"""
    import bpy
    from qy_common import K
    os.makedirs(cache, exist_ok=True); m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); P = N.new('ShaderNodeNewGeometry').outputs['Position']; acc = None; tot = None
    for i, v in enumerate(vs):
        f = os.path.join(cache, os.path.basename(os.path.dirname(os.path.dirname(v.file))) + '_' + os.path.basename(v.file)); cached(v, f); im = bpy.data.images.load(f, check_existing=True)
        cb = N.new('ShaderNodeCombineXYZ')
        src = P
        if v.cf: e = N.new('ShaderNodeAttribute'); e.attribute_name = v.cf[0]; src = e.outputs['Vector']
        for j, (C, S, fl) in enumerate(((v.U, v.w, 0), (v.V, v.h, 1))):
            d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L.new(src, d.inputs[0]); d.inputs[1].default_value = tuple(C[:3] / S); q = M('ADD', d.outputs['Value'], float(C[3] / S)); L.new(M('SUBTRACT', 1., q) if fl else q, cb.inputs[j])
        t = N.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Cubic'; t.extension = 'MIRROR' if v.cf or v.clean else 'EXTEND'; L.new(cb.outputs[0], t.inputs[0]); a = N.new('ShaderNodeAttribute'); a.attribute_name = attrs[i]; w = a.outputs['Fac']; s = N.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; L.new(t.outputs['Color'], s.inputs[0]); L.new(w, s.inputs['Scale'])
        if acc is None: acc, tot = s.outputs[0], w
        else: p = N.new('ShaderNodeVectorMath'); p.operation = 'ADD'; L.new(acc, p.inputs[0]); L.new(s.outputs[0], p.inputs[1]); acc = p.outputs[0]; tot = M('ADD', tot, w)
    s = N.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; L.new(acc, s.inputs[0]); L.new(M('DIVIDE', 1., M('MAXIMUM', tot, 1e-4)), s.inputs['Scale']); c = s.outputs[0]
    import scan_mats as SM
    h = SM._lum(N, L, c)
    if extra: c, h = extra(N, L, c, h, M)
    c = SM.adjust(N, L, c, gain, 1., sat); at = lambda n: SM._attr(N, n)
    L.new(c, B.inputs['Base Color']); g = K.bump(N, L, h, bump, dist); L.new(g, B.inputs['Normal']); L.new(M('ADD', rough[0], M('MULTIPLY', at('mo'), rough[1] - rough[0])), B.inputs['Roughness']); B.inputs['Specular IOR Level'].default_value = .16; return m



def shift(nt, dot, off):
    """整件挪了 off 以後，把投影座標補回來：P·U + c 變成 (P + off)·U + c。"""
    a = dot.outputs['Value'].links[0].to_node; j = next(k for k in (0, 1) if not a.inputs[k].is_linked); a.inputs[j].default_value += float(np.dot(np.array(dot.inputs[1].default_value[:]), np.array(off)))


if __name__ == '__main__':
    v = View(sys.argv[1], (1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0)); o = np.concatenate([v.a, np.stack([v.M['mo'], v.M['mw'], v.M['li']], 2), np.repeat((v.M['hp'] * 2 + .5)[..., None], 3, 2)], 1); write(o, sys.argv[2]); ys, xs = np.nonzero(v.k); print('OK', v.w, v.h, 'x', xs.min(), xs.max(), 'y', ys.min(), ys.max())
