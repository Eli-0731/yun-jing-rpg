# 照片底圖材質（tex_src/tile/，由 make_tile.py 從 tex_src/*.png 做成無縫；生成說明見 tex_src/prompt.txt）：底圖給顏色和細起伏，再疊大片深淺、凹處積髒、稜角磨白、牆腳濕痕、苔。
#   m = wood('GD_Wood', 'wood_brown', …)；全部組件做完後呼叫 lay_uv(objs)：木紋順著每根木頭走、罈子繞著罈身包。
#   目的：不要再有「平塗＋一樣亮」的塑膠感。反光一律壓低，粗糙度跟著底圖變。
import bpy, os, math, random
import numpy as np
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
from qy_common import K
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'tex_src', 'tile'); V, fb = P.V, K.fb


def track(mod, *names):
    """P.plank／timber／pole 這些局部 Z＝木紋的零件，做出來時記一筆，貼圖才知道順哪個方向。"""
    for n in names:
        f = getattr(mod, n)
        if getattr(f, 'tracked', 0): continue
        def g(*a, _f=f, **k): o = _f(*a, **k); o['gax'] = 2; return o
        g.tracked = 1; setattr(mod, n, g)


# ---------- 貼圖座標 ----------
def lay_uv(objs):
    for o in objs:
        m = o.data.materials[0] if o.data.materials else None; k = m.get('guv') if m else None
        if k == 'wood' and 'gframe' in o: frame_uv(o, *o['gframe'])
        elif k == 'wood': wood_uv(o)
        elif k == 'jar': jar_uv(o)
        elif k == 'sheet': sheet_uv(o, m.get('rep', 1.))
        elif k == 'thatch': thatch_uv(o)
def _arr(o):
    me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); nl = len(me.loops); lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv); nf = len(me.polygons); fn = np.empty(nf * 3, np.float32); me.polygons.foreach_get('normal', fn); ls = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', ls); return me, co.reshape(-1, 3), lv, fn.reshape(-1, 3), np.repeat(np.arange(nf), ls), nf
def _put(me, uv, end=None):
    l = me.uv_layers.get('GUV') or me.uv_layers.new(name='GUV'); l.data.foreach_set('uv', uv.astype(np.float32).ravel())
    a = me.attributes.get('gend') or me.attributes.new('gend', 'FLOAT', 'FACE'); a.data.foreach_set('value', (np.zeros(len(me.polygons)) if end is None else end).astype(np.float32))
def wood_uv(o):
    me, co, lv, fn, lf, nf = _arr(o); rs = np.random.RandomState(abs(hash((o.name, len(co)))) % 99991 if False else (sum(map(ord, o.name)) * 131 + len(co)) % 99991)
    if 'lco' in me.attributes:                                                    # 彎木料：用頂點上存的順木料座標
        c = np.empty(len(co) * 3, np.float32); me.attributes['lco'].data.foreach_get('vector', c); c = c.reshape(-1, 3); ln = np.empty(len(co) * 3, np.float32); me.attributes['lno'].data.foreach_get('vector', ln); end = np.bincount(lf, ln.reshape(-1, 3)[lv, 2], nf) / np.bincount(lf, minlength=nf) > .9; A, B_, S = c[:, 0], c[:, 1], c[:, 2]; box = None
    else:
        ax = o.get('gax'); ce = (co.min(0) + co.max(0)) / 2; d = co - ce
        if ax is None:
            sp = np.ptp(co, axis=0)
            if len(co) > 3: w, E = np.linalg.eigh(np.cov(d.T)); E = E[:, ::-1]
            al = np.abs(E[:, 0]); E = np.eye(3)[[int(al.argmax()), (int(al.argmax()) + 1) % 3, (int(al.argmax()) + 2) % 3]].T if al.max() > .985 else E
            if sp.max() > 0 and al.max() > .985: k = int(sp.argmax()); E = np.eye(3)[[k, (k + 1) % 3, (k + 2) % 3]].T
        else: E = np.eye(3)[[2, 0, 1]].T
        S, A, B_ = d @ E[:, 0], d @ E[:, 1], d @ E[:, 2]; end = np.abs(fn @ E[:, 0]) > .80
    r = np.hypot(A, B_); ang = np.arctan2(B_, A); side = ~end; un = None; sm_ = o.get('seam')
    if sm_ is not None: ang = np.mod(ang - sm_, 2 * math.pi)                      # 圓木的接縫轉到看不到的那一側
    if 'lco' in me.attributes:
        fa, fb_ = np.bincount(lf, A[lv], nf) / np.bincount(lf, minlength=nf), np.bincount(lf, B_[lv], nf) / np.bincount(lf, minlength=nf); wa, wb = np.ptp(A) / 2 + 1e-6, np.ptp(B_) / 2 + 1e-6; sel = np.abs(fa / wa) > np.abs(fb_ / wb); corner = np.mean(r > .93 * np.hypot(wa, wb)); round_ = corner < .02
    else: na, nb = np.abs(fn @ E[:, 1]), np.abs(fn @ E[:, 2]); sel = na > nb; q = np.maximum(na, nb)[side]; round_ = q.size and np.mean(q > .96) < .45
    round_ = o.get('round', round_)
    ls, la, lb = S[lv], A[lv], B_[lv]; off = rs.rand(4) * 3
    if round_:                                                                   # 圓木：繞著包，接縫轉到背面
        R0 = float(np.median(r)); f0 = np.zeros(nf); np.maximum.at(f0, lf, ang[lv]); a = ang[lv]; a = np.where((f0[lf] - a) > math.pi, a + 2 * math.pi, a); w_ = o.get('wrap'); u = a / (2 * math.pi) * max(1, round(2 * math.pi * R0 / w_)) * w_ if w_ else a * R0      # wrap＝底圖幾公尺寬：整數張繞一圈，沒有接縫
    else: u = np.where(sel[lf], lb + .37, la)
    uv = np.stack([u + off[0], ls * (1 if rs.rand() < .5 else -1) + off[1]], 1); e = end[lf]; rm = max(float(r.max()), .01); uv[e] = np.stack([la[e] / rm / 2.1 + .5, lb[e] / rm / 2.1 + .5], 1); _put(me, uv, end)
def frame_uv(o, W, H):
    """四根木料斜角接成的框：上下兩根木紋橫走、左右兩根木紋直走，側面不能變成鋸斷的年輪。"""
    me, co, lv, fn, lf, nf = _arr(o); n = np.bincount(lf, minlength=nf); fx, fz = (np.bincount(lf, co[lv, k], nf) / n for k in (0, 2)); up = (W - np.abs(fx) < H - np.abs(fz))[lf]; x, y, z = co[lv].T; flat = (np.abs(fn[:, 1]) > .6)[lf]
    _put(me, np.stack([np.where(flat, np.where(up, x, z), y + .31) + np.where(up, .17 * np.sign(fx)[lf] + .4, .13 * np.sign(fz)[lf]), np.where(up, z, x)], 1))
def jar_uv(o):
    """繞罈身一圈貼三次（小罈兩次），接縫由材質用錯開半張的第二次取樣蓋掉；釉的下緣順著角度高高低低。"""
    me, co, lv, fn, lf, nf = _arr(o); ce = (co.min(0) + co.max(0)) / 2; z0, z1 = co[:, 2].min(), co[:, 2].max(); a = np.arctan2(co[:, 1] - ce[1], co[:, 0] - ce[0])[lv]; m = np.full(nf, -9.); np.maximum.at(m, lf, a); a = np.where(m[lf] - a > math.pi, a + 2 * math.pi, a)
    rs = np.random.RandomState((sum(map(ord, o.name)) * 97 + int(abs(ce[0] * 1e3)) * 13 + int(abs(ce[1] * 1e3))) % 99991); p = rs.rand(8) * 6.3; w = .055 * np.sin(a + p[0]) + .040 * np.sin(2 * a + p[1]) + .026 * np.sin(5 * a + p[2]) + .016 * np.sin(9 * a + p[3]) + rs.uniform(-.07, .05); v = (co[lv, 2] - z0) / (z1 - z0); _put(me, np.stack([a / (2 * math.pi) * (3 if z1 - z0 > .3 else 2) + rs.rand(), np.clip(v + w * np.clip(1 - ((v - .42) / .5) ** 2, 0, 1), 0, 1)], 1))
def thatch_uv(o):
    """茅草片：草莖沿局部 Y（往屋簷流）。上下面照 x–y，前後簷口的草直直垂下，兩側看到的是一層層躺著的草。"""
    me, co, lv, fn, lf, nf = _arr(o); x, y, z = co[lv].T; q = np.abs(fn) * np.array([1., 1.15, 1.]); k = q.argmax(1)[lf]; rs = np.random.RandomState(sum(map(ord, o.name)) % 99991); a = rs.rand(2) * 5
    _put(me, np.stack([np.where(k == 0, z * 1.4 + .3, x) + a[0], np.where(k == 1, z, y) + a[1]], 1))
def sheet_uv(o, rep):
    me, co, lv, fn, lf, nf = _arr(o); g = lambda n: (lambda x: (me.attributes[n].data.foreach_get('value', x), x)[1])(np.empty(len(co), np.float32)); u, v = g('cu')[lv], g('cv_')[lv]; m = np.zeros(nf); np.maximum.at(m, lf, u); u = np.where(m[lf] - u > .5, u + 1, u); _put(me, np.stack([u * rep, v], 1))


# ---------- 節點 ----------
def _img(N, file, cs='sRGB'):
    if not os.path.exists(os.path.join(TEX, file + '.jpg')): print('GD 缺底圖', file, flush=True); file = 'wood_brown'
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, file + '.jpg'), check_existing=True); t.image.colorspace_settings.name = cs; t.extension = 'REPEAT'; return t
def _lum(N, L, c): b = N.new('ShaderNodeRGBToBW'); L.new(c, b.inputs[0]); return b.outputs[0]
def _attr(N, n): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Fac']
def plate(N, L, file, size, guv=False, off=(0, 0, 0), fit=False):
    """一張底圖。guv＝照木紋座標貼；不然用三向投影（接縫會融合）。fit＝貼圖座標已經是 0–1，不除尺寸。"""
    t = _img(N, file); mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = off
    if guv:
        u = N.new('ShaderNodeUVMap'); u.uv_map = 'GUV'; L.new(u.outputs[0], mp.inputs['Vector'])
        if not fit: mp.inputs['Scale'].default_value = tuple(1 / q for q in size) if isinstance(size, tuple) else (1 / size,) * 3
    else: L.new(N.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = (1 / size,) * 3; t.projection = 'BOX'; t.projection_blend = .22
    L.new(mp.outputs[0], t.inputs['Vector']); return t.outputs['Color']
def two(N, L, file, size, guv, seed=0):
    """同一張底圖取兩個地方，用大塊雜訊交錯，看不出重複。"""
    a, b = plate(N, L, file, size, guv), plate(N, L, file, size * 1.13, guv, (.37 + seed, .61, .23)); return K.mix(N, L, K.mask(N, L, K.nz(N, L, 2.3 / max(size, .2) * .5, 3, .55), .44, .56), a, b)
def adjust(N, L, c, gain=(1, 1, 1), gamma=1., sat=1.):
    if gamma != 1: g = N.new('ShaderNodeGamma'); L.new(c, g.inputs[0]); g.inputs[1].default_value = gamma; c = g.outputs[0]
    if sat != 1: h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; L.new(c, h.inputs['Color']); c = h.outputs[0]
    return K.mix(N, L, 1, c, gain, 'MULTIPLY')
def finish(m, N, L, B, c, h, rough=(.78, .98), bump=.7, dist=.003, blotch=.30, tv=.24, cav=.85, cav_d=.05, cavc=(.30, .24, .19), wear=.0, wearc=(.42, .33, .24), wear_r=.008, wet=0., wetc=(.42, .36, .29), dust=0., dustc=(.30, .26, .20), moss=0., mreach=.0, spec=.22, mpatch=0., mattr='ms', mossy=0, mlow=0., mcol=(.88, .74, .42), paint=None):
    """共同收尾：大片深淺→每件深淺→凹處積髒→稜角磨白→腳邊濕→朝上積灰→苔。"""
    M = lambda *a: K.mth(N, L, *a); lum = _lum(N, L, h); big = K.nz(N, L, 1.7, 4, .6); mid = K.nz(N, L, 7, 5, .62)
    s = M('ADD', M('MULTIPLY', M('SUBTRACT', big, .5), 2.2 * blotch), M('ADD', M('MULTIPLY', M('SUBTRACT', mid, .5), 1.4 * blotch), M('ADD', 1., M('MULTIPLY', M('SUBTRACT', _attr(N, 'tv'), .5), tv)))); vs = N.new('ShaderNodeVectorMath'); vs.operation = 'SCALE'; L.new(c, vs.inputs[0]); L.new(s, vs.inputs['Scale']); c = vs.outputs[0]
    if paint: c = paint(N, L, c, M)                                              # 這一件專屬的痕跡（鏽水、褪色、花紋）
    if wear:                                                                     # 稜角磨白：只在真的稜線上（倒角法線和面法線差很多的地方），一段一段的
        bv = N.new('ShaderNodeBevel'); bv.samples = 4; bv.inputs['Radius'].default_value = wear_r; dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(bv.outputs[0], dt.inputs[0]); L.new(N.new('ShaderNodeNewGeometry').outputs['Normal'], dt.inputs[1]); w = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ADD', dt.outputs['Value'], M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 22, 6, .7), .5), .42)), .86, .985)), wear, True); c = K.mix(N, L, w, c, K.mix(N, L, .45, wearc, c))
    if dust: up = K.mask(N, L, K.normal_z(N, L), .45, .95); c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', up, dust), K.mask(N, L, mid, .35, .62)), c, dustc)
    if wet: z = M('ADD', K.obj_z(N, L) if False else Q.world_z(N, L), M('MULTIPLY', M('SUBTRACT', mid, .5), .22)); c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, z, wet * .25, wet)), .85), c, K.mix(N, L, 1, c, wetc, 'MULTIPLY'))
    if cav: ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = cav_d; d = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ADD', ao.outputs['AO'], M('MULTIPLY', M('SUBTRACT', mid, .5), .35)), .38, .92)), cav, True); c = K.mix(N, L, d, c, K.mix(N, L, 1, c, cavc, 'MULTIPLY'))
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = dist; L.new(lum, bp.inputs['Height']); nr = bp.outputs[0]; ro = K.mth(N, L, 'ADD', rough[0], M('MULTIPLY', K.mask(N, L, M('ADD', M('MULTIPLY', lum, .6), M('MULTIPLY', mid, .5)), .15, .75), rough[1] - rough[0]))
    if moss or mossy:
        t = plate(N, L, 'moss', .30); k = M('ADD', M('ADD', _attr(N, mattr), M('MULTIPLY', M('MULTIPLY', K.mask(N, L, K.nz(N, L, 3.1, 6, .66), .47, .62), M('SUBTRACT', 1, K.mask(N, L, Q.world_z(N, L), mlow * .35, mlow)) if mlow else 1.), mpatch)), M('ADD', M('MULTIPLY', K.mask(N, L, K.normal_z(N, L), .1, .9), moss), M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, Q.world_z(N, L), 0, mreach)), moss * .8) if mreach else 0.)); k = K.mask(N, L, M('ADD', M('MULTIPLY', k, .60), M('SUBTRACT', K.nz(N, L, 5.5, 7, .68), .12)), .74, .82); c = K.mix(N, L, k, c, adjust(N, L, t, mcol, 1.0, .80)); b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = .9; b2.inputs['Distance'].default_value = .010; L.new(M('ADD', M('MULTIPLY', M('MULTIPLY', _lum(N, L, t), 1.2), k), M('MULTIPLY', k, .8)), b2.inputs['Height']); L.new(nr, b2.inputs['Normal']); nr = b2.outputs[0]
    L.new(c, B.inputs['Base Color']); L.new(nr, B.inputs['Normal']); L.new(ro, B.inputs['Roughness']); B.inputs['Specular IOR Level'].default_value = spec; return m


# ---------- 單件專屬的痕跡 ----------
def clods(scale=6.5, amt=.80):
    """夯土牆曬裂：不規則的裂縫把土面分成一塊一塊，有的裂得深、有的看不出來，每塊深淺差一點。"""
    def f(N, L, c, M):
        tc = N.new('ShaderNodeTexCoord'); wb = N.new('ShaderNodeTexNoise'); wb.inputs['Scale'].default_value = 7; wb.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], wb.inputs['Vector']); v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; L.new(wb.outputs['Color'], v.inputs[0]); v.inputs[1].default_value = (.16, .16, .16); L.new(tc.outputs['Object'], v.inputs[2])
        vo = [N.new('ShaderNodeTexVoronoi') for _ in range(2)]; vo[0].feature = 'DISTANCE_TO_EDGE'
        for q in vo: q.inputs['Scale'].default_value = scale; L.new(v.outputs[0], q.inputs['Vector'])
        d = vo[0].outputs['Distance']; deep = K.mask(N, L, K.nz(N, L, 2.6, 4, .6), .40, .62); ln = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, d, .010, .050)), M('ADD', .30, M('MULTIPLY', deep, .70))); sh = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, d, .03, .17)), .30)
        c = K.mix(N, L, .22, c, K.mix(N, L, 1, c, K.ramp(N, L, _lum(N, L, vo[1].outputs['Color']), [(.2, (.70, .68, .64)), (.8, (1.35, 1.32, 1.24))]), 'MULTIPLY')); c = K.mix(N, L, sh, c, K.mix(N, L, 1, c, (.62, .54, .46), 'MULTIPLY')); return K.mix(N, L, M('MULTIPLY', ln, amt), c, (.075, .045, .022))
    return f


# ---------- 各種材質 ----------
def wood(name, file='wood_brown', size=.50, gain=(1, 1, 1), gamma=1.12, sat=1., wrapped=False, relief=False, **k):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); m['guv'] = 'wood'; a = plate(N, L, file, size, True); b = plate(N, L, file, (size, size * 1.31, 1) if wrapped else size * 1.31, True, (.43, .17, 0));      # wrapped＝圓柱整圈接得起來，第二次取樣只能改長度方向
    c = K.mix(N, L, _attr(N, 'mx') if relief else K.mask(N, L, K.nz(N, L, 1.6, 3, .5), .46, .54), a, b); e = K.mix(N, L, 1, plate(N, L, 'wood_end', 1, True, fit=True), (.62, .56, .50), 'MULTIPLY'); g = _attr(N, 'gend'); c = adjust(N, L, K.mix(N, L, g, c, e), gain, gamma, sat)
    d = dict(rough=(.80, 1.), bump=.85, dist=.0035, wear=.45, wearc=(.33, .235, .15), cav=.85, dust=.30); d.update(k); return finish(m, N, L, B, c, c, **d)
def box(name, file, size, gain=(1, 1, 1), gamma=1.1, sat=1., metal=0., even=False, **k):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); c = K.mix(N, L, 1, plate(N, L, file, size), plate(N, L, file, size, False, (.31, .44, .27)), 'DARKEN') if even else two(N, L, file, size, False); c = adjust(N, L, c, gain, gamma, sat);          # even＝底圖上的白斑、髒點不要（兩處取深的）
    B.inputs['Metallic'].default_value = metal; return finish(m, N, L, B, c, c, **k)
def cloth(name, file, size=.25, gain=(1, 1, 1), sat=1., even=False, **k):
    d = dict(rough=(.94, 1.), bump=.9, dist=.0016, blotch=.50, cav=.9, cav_d=.05, dust=.10, dustc=(.20, .17, .135), spec=.05); d.update(k); m = box(name, file, size, gain, sat=sat, even=even, **d); B = K.nodes(m)[2]; return m
def round_plate(N, L, file):
    """繞一圈的底圖：同一張取兩次、錯開半張，接縫的地方換另一次，圖不用鏡射（鏡射會左右對稱，很假）。"""
    M = lambda *a: K.mth(N, L, *a); u = N.new('ShaderNodeUVMap'); u.uv_map = 'GUV'; o = []
    for q in (0, .5):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (q, 0, 0); L.new(u.outputs[0], mp.inputs['Vector']); sp = N.new('ShaderNodeSeparateXYZ'); L.new(mp.outputs[0], sp.inputs[0]); fr = M('FRACT', sp.outputs[0], 0.); cb = N.new('ShaderNodeCombineXYZ'); L.new(fr, cb.inputs[0]); L.new(M('ADD', M('MULTIPLY', sp.outputs[1], .985), .008), cb.inputs[1]); t = _img(N, file); L.new(cb.outputs[0], t.inputs['Vector']); o.append((t.outputs['Color'], fr))
    d = M('ABSOLUTE', M('SUBTRACT', o[0][1], .5), 0.); return K.mix(N, L, K.mask(N, L, M('ADD', d, M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 26, 4, .65), .5), .10)), .36, .42), o[0][0], o[1][0])
def jar(name, gain=(.80, .66, .62), clay=(.92, .83, .65), bare=False, **k):
    """酒罈：釉和露胎在同一張圖上，照罈身高度包。釉面啞亮、露胎全糙，兩邊分開調。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); m['guv'] = 'jar'; M = lambda *a: K.mth(N, L, *a); c = K.mix(N, L, .62, plate(N, L, 'clay_bare', .34), K.mix(N, L, 1, plate(N, L, 'stone_tan', .26), (1.05, .74, .54), 'MULTIPLY')) if bare else round_plate(N, L, 'glaze_jar'); lm = _lum(N, L, c); cl = 1. if bare else K.mask(N, L, lm, .085, .17); gr = K.mask(N, L, K.nz(N, L, 9, 8, .7), .46, .66); e = adjust(N, L, c if bare else K.mix(N, L, .66, c, K.mix(N, L, 1, plate(N, L, 'stone_tan', .26), (1.15, .82, .58), 'MULTIPLY')), clay, 1.12, .74); e = K.mix(N, L, M('MULTIPLY', gr, .7), e, K.mix(N, L, 1, e, (.46, .40, .34), 'MULTIPLY')); c = e if bare else K.mix(N, L, cl, adjust(N, L, c, gain, 1.12), e)
    d = dict(bump=.85, dist=.004, blotch=.42, cav=.85, cav_d=.07, dust=.35, spec=.18 if bare else .42, wear=.15, wearc=(.30, .20, .14)); d.update(k); finish(m, N, L, B, c, c, **d)
    if not bare: L.new(M('ADD', M('MULTIPLY', cl, .55), M('ADD', .29, M('MULTIPLY', K.mask(N, L, K.nz(N, L, 14, 7, .7), .40, .66), .26))), B.inputs['Roughness'])
    return m
def lime(name, size=1.25, gain=(1, 1, 1), eg=(1, 1, 1), **k):
    """白灰牆：底圖之外，成群的小塊剝落和刮痕透出底下黃土（幾何挖不出來的細碎部分），雨水往下帶的黃漬。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); c = adjust(N, L, two(N, L, 'lime_wall', size, False), gain, 1.25); e = adjust(N, L, plate(N, L, 'earth_wall', .95), eg, 1.1, .84)
    grp = K.mask(N, L, K.nz(N, L, 1.5, 4, .6), .44, .62); sp = K.mask(N, L, M('ADD', K.nz(N, L, 13, 9, .74), M('MULTIPLY', grp, .13)), .632, .650); st = K.mask(N, L, K.nz(N, L, 1, 7, .68, (5.5, 5.5, .55)), .50, .74); c = K.mix(N, L, M('MULTIPLY', st, .62), c, K.mix(N, L, 1, c, (.60, .47, .30), 'MULTIPLY')); gr = K.mask(N, L, K.nz(N, L, 4.2, 9, .72), .48, .70); c = K.mix(N, L, M('MULTIPLY', gr, .45), c, K.mix(N, L, 1, c, (.58, .52, .44), 'MULTIPLY')); c = K.mix(N, L, sp, c, e); return finish(m, N, L, B, c, c, **k)
def leaf(name, rep=10., gain=(1.55, 1.22, .92), **k):
    """乾葉子：枯褐帶一點灰綠，隔一片深一片淺，邊緣焦黃。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); m['guv'] = 'sheet'; m['rep'] = rep; M = lambda *a: K.mth(N, L, *a); r = plate(N, L, 'leaf_dry', 1, True, fit=True); n = K.nz(N, L, 9, 3, .5); c = K.mix(N, L, K.mask(N, L, n, .40, .58), adjust(N, L, r, gain, 1.25, .62), adjust(N, L, r, (1.20, 1.06, .86), 1.25, .50)); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, K.nz(N, L, 30, 7, .7), .52, .64), .75), c, K.mix(N, L, 1, c, (1.25, .72, .42), 'MULTIPLY'))
    d = dict(rough=(.85, 1.), bump=1., dist=.004, blotch=.45, tv=.4, cav=.9, spec=.14, wear=.5, wearc=(.34, .25, .14), wear_r=.004); d.update(k); return finish(m, N, L, B, c, c, **d)
def thatch(name, size=.62, gain=(1, 1, 1), grey=.5, under=.72, **k):
    """舊茅草：底圖的草莖順著屋面往下；雨淋的大片灰褐、向陽處金褐，朝下的面被煙燻暗，苔只長在朝上的地方。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); m['guv'] = 'thatch'; M = lambda *a: K.mth(N, L, *a); c = adjust(N, L, two(N, L, 'thatch_old', size, True), gain, 1.10)
    g = K.mask(N, L, M('ADD', K.nz(N, L, 1.3, 6, .62), M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 9, 6, .7), .5), .25)), .46, .66); c = K.mix(N, L, M('MULTIPLY', g, grey), c, adjust(N, L, c, (.74, .72, .70), 1., .45)); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, K.nz(N, L, 3.4, 7, .7), .52, .66), .45), c, K.mix(N, L, 1, c, (.46, .42, .38), 'MULTIPLY'))
    d = dict(rough=(.93, 1.), bump=1., dist=.012, blotch=.40, tv=.55, cav=.9, cav_d=.07, cavc=(.34, .27, .20), spec=.06); d.update(k); dn = K.mask(N, L, M('MULTIPLY', K.normal_z(N, L), -1), -.05, .45)
    def smoke(N, L, c, M): return K.mix(N, L, M('MULTIPLY', dn, under), c, K.mix(N, L, 1, c, (.34, .27, .20), 'MULTIPLY'))
    return finish(m, N, L, B, c, c, paint=smoke, **d)
def trod(name, size=.92, gain=(1, 1, 1), sat=1., straw_gain=(.62, .56, .46), **k):
    """馬棚踩爛的泥地：底圖之外，蹄印和低處潮濕發黑（wet 屬性），站馬的地方踩進一層爛草（straw 屬性），一塊一塊露出泥。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); c = adjust(N, L, two(N, L, 'mud_trod', size, False), gain, 1.08, sat); w = K.mask(N, L, _attr(N, 'wet'), .16, .50); c = K.mix(N, L, M('MULTIPLY', w, .80), c, K.mix(N, L, 1, c, (.42, .37, .33), 'MULTIPLY'))
    h = adjust(N, L, two(N, L, 'hay', .60, False, .2), straw_gain, 1.15, .85); lm = _lum(N, L, h); q = M('ADD', _attr(N, 'straw'), M('ADD', M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 7, 7, .7), .5), 1.1), M('MULTIPLY', M('SUBTRACT', lm, .12), 1.6))); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, q, .42, .62), .88), c, h)
    d = dict(rough=(.90, 1.), bump=1., dist=.009, blotch=.34, tv=0., cav=.8, cav_d=.05, spec=.10); d.update(k); return finish(m, N, L, B, c, c, **d)
def cord(name, pts, r, mat, nu=6, step=.022, cap=False):
    """一條繩：先把轉折磨圓、等距重取點，截面方向一路帶著走（不會突然翻轉、夾扁）；貼圖座標＝（繞一圈 0–1，沿繩長幾公尺）。"""
    pts = [Vector(p) for p in pts]; n = len(pts); q = []
    for i in range(n - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]; m = max(1, math.ceil((c - b).length / step))
        for j in range(m): t = j / m; q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    q.append(pts[-1]); ac = [0.]
    for a, b in zip(q, q[1:]): ac.append(ac[-1] + (b - a).length)
    m = max(3, round(ac[-1] / step)); w = []; j = 0
    for i in range(m + 1):
        t = ac[-1] * i / m
        while j < len(q) - 2 and ac[j + 1] < t: j += 1
        w.append(q[j].lerp(q[j + 1], (t - ac[j]) / max(ac[j + 1] - ac[j], 1e-9)))
    q = w; n = len(q); T_ = [(q[min(i + 1, n - 1)] - q[max(i - 1, 0)]).normalized() for i in range(n)]; u = T_[0].orthogonal().normalized(); co, ln = [], [0.]
    for i in range(n):
        u = (u - T_[i] * u.dot(T_[i])).normalized(); v = T_[i].cross(u); co += [q[i] + r * (math.cos(math.tau * k / nu) * u + math.sin(math.tau * k / nu) * v) for k in range(nu)]
        if i: ln.append(ln[-1] + (q[i] - q[i - 1]).length)
    fs, uv = [], []
    for i in range(n - 1):
        for k in range(nu): fs.append((i * nu + k, i * nu + (k + 1) % nu, (i + 1) * nu + (k + 1) % nu, (i + 1) * nu + k)); uv += [(k / nu, ln[i]), ((k + 1) / nu, ln[i]), ((k + 1) / nu, ln[i + 1]), (k / nu, ln[i + 1])]
    if cap:
        for e, i in ((-1, 0), (1, n - 1)): fs.append([i * nu + k for k in range(nu)][::e]); uv += [(.5, ln[i])] * nu
    me = bpy.data.meshes.new(name); me.from_pydata(co, [], fs); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(fs)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); _put(me, np.array(uv)); j0 = int(abs(q[0].x * 977 + q[0].y * 613 + q[0].z * 389)) % 997; nf = len(fs)
    for an, vals in (('ck', [i % nu for i in range(nf)]), ('cj', [j0 + i // nu for i in range(nf)])): me.attributes.new(an, 'INT', 'FACE').data.foreach_set('value', vals)
    return o
def rope_swatch(mat, n=45, step=.022, r=.008, k=2.5, at=(0, 0, -3)):
    """一段拉直、放大 k 倍的繩子，只拿來烘貼圖：馬棚上五十幾公尺的繩全部共用它，遊戲把貼圖縮到 1024 還看得到搓紋。"""
    o = cord('RopeSwatch', [(i * step, 0, 0) for i in range(n + 1)], r, mat, 6, step); me = o.data
    for v in me.vertices: v.co = v.co * k + V(*at)
    nf = len(me.polygons); me.attributes.new('sw', 'INT', 'FACE').data.foreach_set('value', [1 + i for i in range(nf)]); return o
def rope_uv(so, target):
    """每一節繩子的四個角，照抄樣本繩上同一片、下一節的貼圖座標（搓紋一路接下去）。"""
    me, tm = so.data, target.data; g = lambda m, a, t, w=1: (lambda x: (m.attributes[a].data.foreach_get('value', x), x)[1])(np.empty(len(m.polygons), t)); sw = g(tm, 'sw', np.int32); tu = tm.uv_layers.active.data; T_ = {int(sw[p.index]) - 1: [tuple(tu[l].uv) for l in p.loop_indices] for p in tm.polygons if sw[p.index] > 0}; n = len(T_) // 6; ck, cj = g(me, 'ck', np.int32), g(me, 'cj', np.int32); su = me.uv_layers.active.data
    for p in me.polygons:
        q = T_[int(cj[p.index]) % n * 6 + int(ck[p.index]) % 6]
        for i, l in enumerate(p.loop_indices): su[l].uv = q[i % len(q)]
def cord_mat(name, r=.008, plies=3, lay=6.5, gain=(1.25, 1.12, .86), big=1., **k):
    """搓起來的草繩：三股斜斜地繞，溝裡發黑；每一股上的草纖維取自茅草底圖。配 cord() 的座標。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); m['guv'] = 'cord'; M = lambda *a: K.mth(N, L, *a); u = N.new('ShaderNodeUVMap'); u.uv_map = 'GUV'; sp = N.new('ShaderNodeSeparateXYZ'); L.new(u.outputs[0], sp.inputs[0]); x, y = sp.outputs[0], sp.outputs[1]
    ph = M('ADD', M('MULTIPLY', x, plies), M('MULTIPLY', y, plies / (lay * r))); f = M('FRACT', ph, 0.); e = M('SUBTRACT', M('MULTIPLY', f, 2.), 1.); h = M('POWER', M('MAXIMUM', M('SUBTRACT', 1, M('MULTIPLY', e, e)), 0.), .5)
    cb = N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY', ph, .055), cb.inputs[0]); L.new(M('MULTIPLY', y, .9), cb.inputs[1]); t = _img(N, 'thatch_old'); L.new(cb.outputs[0], t.inputs['Vector']); c = adjust(N, L, t.outputs['Color'], gain, 1.05, .9)
    c = K.mix(N, L, M('SUBTRACT', 1, K.mask(N, L, h, .25, .80)), c, K.mix(N, L, 1, c, (.20, .155, .11), 'MULTIPLY')); d = dict(rough=(.93, 1.), blotch=.45, tv=.4, cav=.7, cav_d=.02, cavc=(.40, .32, .24), spec=.06); d.update(k); finish(m, N, L, B, c, c, bump=.01, **d)
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = r * .55 * big; L.new(M('ADD', h, M('MULTIPLY', _lum(N, L, c), .9)), bp.inputs['Height']); L.new(bp.outputs[0], B.inputs['Normal']); return m
def straw_look(name, file, gain=(1, 1, 1)):
    """散草試拍用：每根草隨機取底圖上一點的顏色（進遊戲時改取根部那塊已烘好的貼圖，效果一樣）。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); a = _attr(N, 'tv'); cb = N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY', a, 71.3), cb.inputs[0]); L.new(M('MULTIPLY', a, 37.7), cb.inputs[1]); t = _img(N, file); L.new(cb.outputs[0], t.inputs['Vector']); L.new(adjust(N, L, t.outputs['Color'], gain, 1.05), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; B.inputs['Specular IOR Level'].default_value = .06; m.use_backface_culling = False; return m
def carve_bark(o, file, size, amt=.0045, blur=9):
    """照底圖把圓木表面真的挖出高低：黑裂縫、樹皮掉的地方凹進去，磨亮的地方凸起來。遠看、貼圖縮小以後還看得到粗糙的輪廓。
    先 lay_uv 再呼叫；兩次取樣用哪一張存成 mx 屬性，材質（wood 的 relief=True）照同一份混，凹凸才對得上顏色。"""
    me, co, lv, fn, lf, nf = _arr(o); im = bpy.data.images.load(os.path.join(TEX, file + '.jpg'), check_existing=True); w, h = im.size; p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p); g = p.reshape(h, w, 4)[:, :, :3].mean(2)
    for ax in (0, 1): g = sum(np.roll(g, k, ax) for k in range(-blur, blur + 1)) / (2 * blur + 1)
    g = (g - g.mean()) / g.std(); uv = np.empty(len(lv) * 2, np.float32); me.uv_layers['GUV'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); q = np.zeros((len(co), 2)); q[lv[::-1]] = uv[::-1]
    S = lambda u, v: g[(np.floor(v * h).astype(int)) % h, (np.floor(u * w).astype(int)) % w]; a, b = S(q[:, 0] / size, q[:, 1] / size), S(q[:, 0] / size + .43, q[:, 1] / (size * 1.31) + .17); rs = V(sum(map(ord, o.name)) % 97, len(co) % 89, 0)
    n = np.array([fb(rs + V(float(c[0]) * 3, float(c[1]) * 3, float(c[2]) * 1.7), 1, 3) for c in co]); mx = np.clip((n + .06) / .12, 0, 1); Q.set_attr(o, 'mx', [float(x) for x in mx]); d = np.clip(a * (1 - mx) + b * mx, -2.4, 1.6) * amt
    no = np.empty(len(co) * 3, np.float32); me.vertex_normals.foreach_get('vector', no); no = no.reshape(-1, 3); side = np.abs(no[:, 2]) < .6; co = co + no * (d * side)[:, None]; me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.update()
