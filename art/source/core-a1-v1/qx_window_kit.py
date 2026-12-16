# 青溪村窗戶套件 v1（12/04）：設計圖裡的 6 種窗，取代原本「均勻方格＋白光」那一種
#   blender -b --factory-startup -P qx_window_kit.py      → windows/window_kit_v1.png、QX_WindowKit_v001.blend
# 每個窗：原點＝窗洞中心、正面朝 −Y、牆厚 .22；build_window(kind, loc, rot_z, w, h, lit)
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
if __name__ == '__main__' and 'WINDOW_KIT_LIB' not in globals():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene; R = random.Random(5)
    exec(open(A1 + 'qx_house_lib.py', encoding='utf-8').read()); load_lib(globals(), seed=5)
WR = random.Random(88)


def mat_oldwood(name, axis='Z', cols=((.034, .017, .008), (.125, .064, .029), (.23, .13, .064))):
    """手削舊木：順著長軸的細木紋、深色裂縫、凸處磨淺、整根深淺不一。axis＝木紋方向"""
    m = bpy.data.materials.new(name); N, L, B = nodes(m); tc = N.new('ShaderNodeTexCoord')
    def stretch(a, c):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (a, c, c) if axis == 'X' else (c, c, a); L.new(tc.outputs['Object'], mp.inputs['Vector']); return mp.outputs[0]
    g1 = noise_tex(N, 1, 8, .65, stretch(1.6, 38), L); g2 = noise_tex(N, 1, 4, .5, stretch(.9, 11), L); g3 = noise_tex(N, 2.3, 4, .6, tc.outputs['Object'], L)
    def mth(op, x, y, z=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, q in enumerate((x, y, z)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[0]
    mix = mth('ADD', mth('MULTIPLY', g1.outputs['Fac'], .45), mth('ADD', mth('MULTIPLY', g2.outputs['Fac'], .3), mth('MULTIPLY', g3.outputs['Fac'], .25)))
    r = ramp(N, [(.36, cols[0]), (.5, cols[1]), (.66, cols[2])]); L.new(mix, r.inputs[0])
    cr = ramp(N, [(.36, (.25, .22, .2)), (.42, (1, 1, 1))]); L.new(g1.outputs['Fac'], cr.inputs[0])   # 裂縫
    geo = N.new('ShaderNodeNewGeometry'); pr_ = ramp(N, [(.47, (.75, .75, .75)), (.5, (1, 1, 1)), (.56, (1.0, 1.0, 1.0))]); L.new(geo.outputs['Pointiness'], pr_.inputs[0])
    m1 = N.new('ShaderNodeMixRGB'); m1.blend_type = 'MULTIPLY'; m1.inputs[0].default_value = 1; L.new(r.outputs['Color'], m1.inputs[1]); L.new(cr.outputs['Color'], m1.inputs[2])
    m2 = N.new('ShaderNodeMixRGB'); m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1; L.new(m1.outputs[0], m2.inputs[1]); L.new(pr_.outputs['Color'], m2.inputs[2])
    L.new(m2.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .7; bp.inputs['Distance'].default_value = .006; L.new(g1.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
    return m


M_WIN = mat_oldwood('QX_WinWoodV', 'Z'); M_WINH = mat_oldwood('QX_WinWoodH', 'X')


class Two:   # 直料、橫料分開，各用自己的木紋方向
    def __init__(s): s.v, s.h = bmesh.new(), bmesh.new()


M_PAPER = mat_simple('QX_WinPaper', [(.3, (.20, .135, .07)), (.7, (.36, .26, .145))], 5, .95, .15)
M_DARK = mat_simple('QX_WinDark', [(.3, (.012, .009, .007)), (.7, (.03, .022, .015))], 2, 1, 0)
M_LIT = bpy.data.materials.new('QX_WinLit'); _wn, _wl, _wb = nodes(M_LIT)
_tc = _wn.new('ShaderNodeTexCoord'); _nz = noise_tex(_wn, 2.6, 3, .5, _tc.outputs['Object'], _wl); _rp = ramp(_wn, [(.3, (.62, .20, .03)), (.7, (1, .50, .13))])
_wl.new(_nz.outputs['Fac'], _rp.inputs[0]); _wl.new(_rp.outputs['Color'], _wb.inputs['Emission Color']); _wl.new(_rp.outputs['Color'], _wb.inputs['Base Color']); _wb.inputs['Emission Strength'].default_value = .55
M_IRON = mat_simple('QX_WinIron', [(.3, (.03, .028, .025)), (.7, (.09, .07, .055))], 20, .5, .4); 


def _bar(bm, M, u0, u1, v0, v1, y0, y1, bev=.004, j=.0015):
    """u 左右、v 上下、y 前後（−y 朝外）；四邊削角、尺寸微抖"""
    u0, u1 = u0 + WR.uniform(-j, j), u1 + WR.uniform(-j, j); v0, v1 = v0 + WR.uniform(-j, j), v1 + WR.uniform(-j, j)
    if isinstance(bm, Two): bm = bm.h if (u1 - u0) > (v1 - v0) else bm.v
    r = bmesh.ops.create_cube(bm, size=1); vs = r['verts']
    for v in vs:
        v.co = Vector(((u0 + u1) / 2 + v.co.x * (u1 - u0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (v0 + v1) / 2 + v.co.z * (v1 - v0)))
    es = list({e for v in vs for e in v.link_edges}); out = bmesh.ops.bevel(bm, geom=es, offset=min(bev, (u1 - u0) * .3, (v1 - v0) * .3, (y1 - y0) * .3), segments=1, affect='EDGES')
    bmesh.ops.transform(bm, matrix=M, verts=list({v for f in out['faces'] for v in f.verts}))


def leaf(bm, pp, M, w, h, pat, skirt=0.0, st=.05, t=.04, b=.018):
    """一扇窗：外框（梃）＋窗格＋下裙板。局部：左下角 (0,0)，厚度 y −t/2..t/2；pp＝窗紙 bmesh"""
    y0, y1 = -t / 2, t / 2
    _bar(bm, M, 0, st, 0, h, y0, y1); _bar(bm, M, w - st, w, 0, h, y0, y1)
    _bar(bm, M, st, w - st, h - st, h, y0 + .002, y1); _bar(bm, M, st, w - st, 0, st * 1.2, y0 + .002, y1)
    lo = st * 1.2
    if skirt:
        _bar(bm, M, st, w - st, lo + skirt, lo + skirt + st * .8, y0 + .002, y1)
        n = 2 if w > .35 else 1
        for k in range(n):
            a = st + (w - 2 * st) * k / n; c = st + (w - 2 * st) * (k + 1) / n
            _bar(bm, M, a + .012, c - .012, lo + .012, lo + skirt - .012, y0 + .012, y1 - .012, .008)
            _bar(bm, M, a, c, lo, lo + skirt, y1 - .014, y1 - .004)
        lo += skirt + st * .8
    x0, x1, z0, z1 = st, w - st, lo, h - st; W_, H_ = x1 - x0, z1 - z0
    yb0, yb1 = -b * .6, b * .6
    V = lambda u, a=0, c=1: _bar(bm, M, x0 + W_ * u - b / 2, x0 + W_ * u + b / 2, z0 + H_ * a, z0 + H_ * c, yb0, yb1, .003)
    H = lambda v, a=0, c=1: _bar(bm, M, x0 + W_ * a, x0 + W_ * c, z0 + H_ * v - b / 2, z0 + H_ * v + b / 2, yb0 - .003, yb1 - .003, .003)
    if pat == 'lamp':      # 燈籠框：上三排小格、兩側小格、中間一塊大的、下兩排長短格
        for u in (.25, .5, .75):
            V(u, .70, 1)
        for u in (.17, .83):
            V(u, 0, .70)
        for v in (.70, .80, .90):
            H(v)
        for v in (.24, .12):
            H(v)
        for v in (.36, .47, .58):
            H(v, 0, .17); H(v, .83, 1)
        V(.5, 0, .12); V(.38, .12, .24); V(.62, .12, .24)
    elif pat == 'flower':  # 花格：中央方框＋四周放射短條（步步錦）
        for u in (.12, .88):
            V(u)
        for v in (.1, .9):
            H(v)
        for (a, c) in ((.30, .70),):
            V(a, .28, .72); V(c, .28, .72); H(.28, a, c); H(.72, a, c)
        for (a, c) in ((.21, .79),):
            V(a, .19, .81); V(c, .19, .81); H(.19, a, c); H(.81, a, c)
        V(.5, .72, 1); V(.5, 0, .28); V(.36, .81, 1); V(.64, .81, 1); V(.36, 0, .19); V(.64, 0, .19)
        for v in (.4, .6):
            H(v, 0, .30); H(v, .70, 1)
        H(.5, 0, .21); H(.5, .79, 1); V(.43, .28, .72); V(.57, .28, .72); H(.5, .43, .57)
    elif pat == 'slat':    # 直櫺＋上下各兩道橫
        n = max(3, round(W_ / .055))
        for k in range(1, n):
            V(k / n)
        for v in (.12, .22, .78, .88):
            H(v)
    elif pat == 'grid':
        n = max(2, round(W_ / .085)); m_ = max(3, round(H_ / .11))
        for k in range(1, n):
            V(k / n)
        for k in range(1, m_):
            H(k / m_)
    elif pat == 'mix':     # 密格夾疏格
        for u in (.2, .4, .6, .8):
            V(u, .62, 1); V(u, 0, .3)
        for u in (.2, .8):
            V(u, .3, .62)
        V(.5, .3, .62)
        for v in (.1, .2, .3, .46, .62, .74, .87):
            H(v)
    if pp is not None:
        _bar(pp, M, x0, x1, z0, z1, yb1 + .001, yb1 + .004, .001, 0)


def build_window(kind, loc=(0, 0, 0), rz=0.0, w=1.0, h=1.0, lit=False, name='QXW'):
    """回傳 root。loc 是窗洞中心（牆外皮）；牆要先留洞 w×h"""
    root = bpy.data.objects.new(f'{name}_{kind}', None); bpy.context.scene.collection.objects.link(root)
    bm = Two(); pp = bmesh.new(); dk = bmesh.new(); T = Matrix.Translation; I = Matrix.Identity(4)
    parts = []
    fr = .085; yf = -.035    # 大框：略凸出牆面
    hw, hh = w / 2, h / 2
    # 四邊大框＝手削木料，上下兩道伸出兩端（設計圖每扇窗都有粗過樑和窗台）
    for s in (-1, 1):
        parts.append(hewn_box('jamb', (s * (hw - fr / 2), .05, 0), (fr, .19, h), M_WIN))
    parts.append(hewn_box('head', (0, .04, hh + fr * .55), (w + .26, .24, fr * 1.35), M_WINH))
    parts.append(hewn_box('sill', (0, -.005, -hh - fr * .45), (w + .30, .33, fr * 1.2), M_WINH))
    ix, iz = hw - fr, hh - .005
    leafs = []
    if kind == 'W1':       # 雙扇燈籠框格窗（K2 洗衣戶）
        for s in (0, 1):
            leafs.append((T((-ix + s * ix, .03, -iz)), ix - .003, 2 * iz, 'lamp', .10))
    elif kind == 'W2':     # 花格固定窗（E3 菜園戶）
        leafs.append((T((-ix, .03, -iz)), 2 * ix, 2 * iz, 'flower', 0))
    elif kind == 'W3':     # 四扇折窗，中間推開（H3 樓上）
        q = ix * .36
        for s_, seq in ((-1, (-22, 30)), (1, (22, -30))):
            m1 = T((s_ * ix, -.005, -iz)) @ Matrix.Rotation(math.radians(seq[0]), 4, 'Z')
            leafs.append((m1 if s_ < 0 else m1 @ T((-q, 0, 0)), q, 2 * iz, 'slat', .16))
            m2 = m1 @ T((-s_ * q, 0, 0)) @ Matrix.Rotation(math.radians(seq[1] + (-seq[0]) * .3), 4, 'Z')
            leafs.append((m2 if s_ < 0 else m2 @ T((-q, 0, 0)), q, 2 * iz, 'slat', .16))
    elif kind == 'W4':     # 撐窗：裡面固定格，外面一扇往上撐開（H2）
        for s in (0, 1):
            leafs.append((T((-ix + s * ix, .07, -iz)), ix - .003, 2 * iz, 'grid', 0))
        am = T((0, -.07, hh - .01)) @ Matrix.Rotation(math.radians(-52), 4, 'X') @ T((-hw + .02, 0, -h * .62))
        leafs.append((am, w - .04, h * .62, 'slat', 0))
        a_ = Vector((hw * .62, -.05, -hh * .55)); b_ = am @ Vector((w * .80, .02, .03)); parts.append(cyl('prop', tuple(a_), tuple(b_), .011, M_WIN, 8))
    elif kind == 'W5':     # 窄高小窗（H3 側牆）
        for s in (0, 1):
            leafs.append((T((-ix + s * ix, .03, -iz)), ix - .003, 2 * iz, 'slat', .09))
    elif kind == 'W6':     # 雙扇密格窗，兩扇往外推開一半（H1、H2 樓上）
        leafs.append((T((-ix, -.01, -iz)) @ Matrix.Rotation(math.radians(-62), 4, 'Z'), ix, 2 * iz, 'mix', 0))
        leafs.append((T((0, .03, -iz)), ix, 2 * iz, 'mix', 0))
    elif kind == 'W7':     # 12/06 門上大窗（設計圖 H3）：左右兩片密格窗扇，中間推開露出室內，窗台放一盆花
        q = ix * .64
        for s in (-1, 1):
            leafs.append((T((-ix if s < 0 else ix - q, .03, -iz)), q, 2 * iz, 'mix', 0))
            parts.append(hewn_box('mull', (s * (ix - q), .04, 0), (.06, .14, 2 * iz), M_WIN))
    for (M, lw, lh, pat, sk) in leafs:
        openleaf = kind in ('W3',) or (kind == 'W4' and M is am if kind == 'W4' else False)
        leaf(bm, None if openleaf or kind == 'W3' else pp, M, lw, lh, pat, sk)
    _bar(dk, I, -ix - .02, ix + .02, -iz - .02, iz + .02, .17, .18, .001, 0)
    for (b_, m_, nm) in ((bm.v, M_WIN, 'lattice'), (bm.h, M_WINH, 'latticeH'), (pp, M_LIT if lit else M_PAPER, 'paper'), (dk, M_LIT if lit and kind in ('W3', 'W4') else M_DARK, 'inner')):
        if len(b_.verts):
            parts.append(from_bm(b_, nm, m_))
    for o in parts:
        o.name = f'{name}_{kind}_{o.name}'; o.parent = root
    root.location = loc; root.rotation_euler.z = rz
    return root


SPEC = {'W7': (1.75, 1.1), 'W1': (1.15, 1.05), 'W2': (1.15, 1.1), 'W3': (1.9, 1.05), 'W4': (1.0, 1.1), 'W5': (.5, 1.15), 'W6': (1.15, 1.05)}
if 'WINDOW_KIT_LIB' not in globals():
    M_DW = mat_simple('DemoPlaster', [(.3, (.50, .43, .33)), (.6, (.66, .58, .46))], 1.6, .95, .5); x = 0; cams = []
    for row, lit in ((0, False), (1, True)):
        x = 0
        for k, (w, h) in SPEC.items():
            gap = 1.15; x += w / 2 + gap / 2; z = 1.35 + row * 2.45
            build_window(k, (x, 0, z), 0, w, h, lit); hw, hh = w / 2, h / 2
            xl, xr, zb, zt = x - hw - gap / 2, x + hw + gap / 2, z - 1.22, z + 1.22
            for (a, b, c, d) in ((xl, x - hw, zb, zt), (x + hw, xr, zb, zt), (x - hw, x + hw, zb, z - hh), (x - hw, x + hw, z + hh, zt)):
                _box_plain('Wall', ((a + b) / 2, .11, (c + d) / 2), (b - a, .22, d - c), M_DW)
            x += w / 2 + gap / 2
    sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.6, .7, .85, 1); bg.inputs[1].default_value = .9
    bpy.ops.object.light_add(type='SUN'); s_ = bpy.context.object; s_.data.energy = 4.2; s_.data.color = (1, .93, .82); s_.data.angle = .01; s_.rotation_euler = (math.radians(48), 0, math.radians(-32))
    bpy.ops.object.camera_add(location=(x / 2, -13, 2.6), rotation=(math.radians(90), 0, 0)); c = bpy.context.object; c.data.type = 'ORTHO'; c.data.ortho_scale = x; sc.camera = c
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
    try:
        p_ = bpy.context.preferences.addons['cycles'].preferences; p_.compute_device_type = 'OPTIX'; p_.get_devices()
        for d_ in p_.devices: d_.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print('gpu', e)
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 2000, int(2000 * 4.95 / x); sc.render.filepath = A1 + 'windows/window_kit_v1.png'; bpy.ops.render.render(write_still=True)
    c.data.type = 'PERSP'; c.data.lens = 50; c.location = (1.2, -4.6, 1.9); c.rotation_euler = (Vector((3.0, 0, 1.45)) - c.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.filepath = A1 + 'windows/window_kit_v1_close.png'; bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=A1 + 'windows/QX_WindowKit_v001.blend')
