# QY09 神龕的零件：舊石塊、弧形石頂、翹角紅紙、斑駁紅漆、樹皮瓦、歪樹幹、香爐
#   頂點屬性：pt 漆還剩多少、bk 紙背、ed 離紙邊多近、ms 苔、so 煙黑、tv 每件深淺、lco 攤平的座標（纖維沿 Z）
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
import bamboo_parts as BP
from qy_common import K
V, fb, sm = P.V, K.fb, P.sm


def _at(N, n, vec=False): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Vector' if vec else 'Fac']


def attr(o, name, fn):
    """照世界座標給頂點屬性：fn(點)→0–1。"""
    bpy.context.view_layer.update(); mw = o.matrix_world; Q.set_attr(o, name, [max(0., min(1., fn(mw @ v.co))) for v in o.data.vertices]); return o


def remap(o, fn):
    """照世界座標改頂點位置（木板頂端照屋頂斜度裁）。"""
    bpy.context.view_layer.update(); mw = o.matrix_world; mi = mw.inverted()
    for v in o.data.vertices: v.co = mi @ fn(mw @ v.co)
    o.data.update(); return o


def cut(o, co, no):
    """用一個平面（世界座標）切掉 no 那一側，切口補起來。"""
    bpy.context.view_layer.update(); mi = o.matrix_world.inverted(); b = bmesh.new(); b.from_mesh(o.data); r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=mi @ Vector(co), plane_no=(mi.to_3x3() @ Vector(no)).normalized(), clear_outer=True)
    ed = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if ed: bmesh.ops.holes_fill(b, edges=ed, sides=0)
    b.to_mesh(o.data); b.free(); o.data.update(); Q.sharp_by_angle(o, 32); return o


# ============ 材質 ============
def paint(m, cols=((.085, .016, .014), (.185, .032, .028), (.285, .070, .060)), rim=.50, cover=.40):
    """斑駁的紅漆（pt＝還剩多少）：順木紋一條條、一塊塊剝掉；漆有厚度，剝口一圈露出灰白的底。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeTexCoord').outputs['Object']; oi = N.new('ShaderNodeObjectInfo'); off = N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY', oi.outputs['Random'], 11.), off.inputs[2]); L.new(M('MULTIPLY', oi.outputs['Random'], 3.), off.inputs[0]); p = Q._vm(N, L, 'ADD', ob, off.outputs[0]); n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p)
    s = M('ADD', M('ADD', M('MULTIPLY', n(1, 6, .70, (34, 34, 9)), .38), M('MULTIPLY', n(1, 5, .74, (140, 140, 17)), .38)), M('MULTIPLY', n(1, 4, .74, (400, 400, 70)), .24)); th = M('SUBTRACT', .76, M('MULTIPLY', _at(N, 'pt'), cover)); e = M('SUBTRACT', s, th)
    k = K.mask(N, L, e, .0, .014); r = M('MULTIPLY', K.mask(N, L, e, -.030, -.002), M('SUBTRACT', 1, k)); c = K.mix(N, L, M('MULTIPLY', r, rim), c, K.mix(N, L, .45, K.mix(N, L, 1, c, (1.7, 1.6, 1.5), 'MULTIPLY'), (.46, .36, .30)))
    q = M('ADD', M('MULTIPLY', n(1, 5, .66, (13, 13, 5)), .6), M('MULTIPLY', n(1, 4, .7, (200, 200, 26)), .4)); pc = K.ramp(N, L, q, [(.32, cols[0]), (.50, cols[1]), (.68, cols[2])])
    pc = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(1, 5, .7, (60, 60, 60)), .56, .66), .45), pc, (.085, .034, .026)); L.new(K.mix(N, L, k, c, pc), B.inputs['Base Color'])
    nm = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].links else None; L.new(K.bump(N, L, M('ADD', k, M('MULTIPLY', r, .25)), .7, .0016, nm), B.inputs['Normal']); return m


def paper_mat(name, cols, back=((.300, .190, .120), (.500, .345, .235)), edge=(.560, .380, .270), fade=.35, stain=.5):
    """褪色的紅紙：太陽曬淡一塊一塊、皺摺泛白、邊緣磨出紙色；背面是米黃的紙。沒有字。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeTexCoord').outputs['Object']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p)
    c = K.ramp(N, L, M('ADD', M('MULTIPLY', n(9, 5, .65), .6), M('MULTIPLY', n(38, 5, .7), .4)), [(.33, cols[0]), (.50, cols[1]), (.67, cols[2])]); c = K.mix(N, L, 1, c, K.ramp(N, L, n(1, 4, .7, (260, 260, 420)), [(.35, (.90, .88, .88)), (.65, (1.10, 1.09, 1.08))]), 'MULTIPLY')
    wr = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(3.6, 3, .5), .5)), .0, .030)); c = K.mix(N, L, M('MULTIPLY', wr, .16), c, cols[3])
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(5, 5, .7), .54, .70), fade), c, cols[3]); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(1, 5, .7, (16, 16, 5)), .54, .68), stain), c, K.mix(N, L, 1, c, (.52, .46, .42), 'MULTIPLY'))
    e = K.mask(N, L, M('ADD', _at(N, 'ed'), M('MULTIPLY', M('SUBTRACT', n(70, 5, .7), .5), .62)), .46, .84); c = K.mix(N, L, M('MULTIPLY', e, .85), c, K.mix(N, L, n(40, 4, .6), (.330, .190, .130), edge))
    b = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(18, 5, .7), .52, .68), .4), K.ramp(N, L, n(14, 5, .65), [(.32, back[0]), (.66, back[1])]), (.42, .16, .12)); L.new(K.mix(N, L, K.mask(N, L, _at(N, 'bk'), .35, .65), c, b), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .90; B.inputs['Specular IOR Level'].default_value = .22; L.new(K.bump(N, L, M('ADD', M('MULTIPLY', n(8, 5, .60), 1.), M('MULTIPLY', n(120, 4, .6), .10)), .55, .0060), B.inputs['Normal']); return m


def old_stone(name, cols=((.070, .055, .038), (.215, .176, .130), (.470, .415, .328)), lich=1., moss=1., soot=True, streak=1., scale=1., crack=1., dots=1.):
    """露天很多年的石頭：礦物顆粒、灰褐深淺、往下流的水痕、一圈圈灰白地衣、細裂；ms 的地方長厚苔，so 的地方被香煙燻黑。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeNewGeometry').outputs['Position']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p); tv = _at(N, 'tv')
    s = M('ADD', M('ADD', M('MULTIPLY', n(5.5, 6, .68), .42), M('MULTIPLY', n(42, 6, .74), .40)), M('MULTIPLY', n(170, 3, .6), .18)); s = M('ADD', s, M('MULTIPLY', M('SUBTRACT', tv, .5), .10)); c = K.ramp(N, L, s, [(.36, cols[0]), (.50, cols[1]), (.63, cols[2])])
    c = K.mix(N, L, 1, c, K._grains(N, L, p, 330 / scale, .78, 1.20), 'MULTIPLY'); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(230, 3, .7), .60, .68), .55), c, (.040, .034, .026))
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(3.4, 4, .6), .52, .66), .30), c, K.mix(N, L, 1, c, (1.22, .98, .74), 'MULTIPLY'))                                # 鐵鏽黃的一片
    st = M('MULTIPLY', K.mask(N, L, n(1, 5, .68, (22, 22, 2.2)), .50, .66), K.mask(N, L, n(3, 3, .5), .40, .58)); c = K.mix(N, L, M('MULTIPLY', st, .62 * streak), c, K.mix(N, L, 1, c, (.42, .40, .37), 'MULTIPLY'))
    cr = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1.7, 7, .60), .5)), .0, .0019)); cr = M('MULTIPLY', cr, K.mask(N, L, n(2.7, 2, .5), .55, .61)); c = K.mix(N, L, M('MULTIPLY', cr, .60 * crack), c, (.020, .016, .012))
    lw = K.mask(N, L, M('ADD', M('MULTIPLY', n(8.5, 3, .5), .72), M('MULTIPLY', n(85, 5, .78), .28)), .548, .570); lw = M('MULTIPLY', lw, K.mask(N, L, n(2.6, 2, .5), .43, .50)); l2 = M('MULTIPLY', K.mask(N, L, M('ADD', M('MULTIPLY', n(27, 3, .5), .7), M('MULTIPLY', n(130, 4, .75), .3)), .60, .63), K.mask(N, L, n(4.4, 3, .5), .46, .58)); vr = N.new('ShaderNodeTexVoronoi'); vr.inputs['Scale'].default_value = 62 / scale; L.new(Q._vm(N, L, 'ADD', p, Q._vm(N, L, 'MULTIPLY', Q._vm(N, L, 'SUBTRACT', Q.K_noise_col(N, L, p, 90), (.5, .5, .5)), (.010, .010, .010))), vr.inputs['Vector']); rz = K._sep_z(N, L, vr.outputs['Color']); rs = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('SUBTRACT', vr.outputs['Distance'], M('MULTIPLY', rz, .42)), .10, .16)), K.mask(N, L, M('ADD', n(3.1, 3, .5), M('MULTIPLY', M('SUBTRACT', n(14, 4, .7), .5), .35)), .545, .60)); lc = M('MAXIMUM', M('MAXIMUM', lw, M('MULTIPLY', l2, .85)), M('MULTIPLY', rs, dots))
    c = K.mix(N, L, M('MULTIPLY', lc, .80 * lich), c, K.ramp(N, L, n(75, 5, .7), [(.34, (.240, .215, .165)), (.52, (.460, .425, .340)), (.70, (.640, .610, .500))]))
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 12; ao.inputs['Distance'].default_value = .05; d = M('SUBTRACT', 1, K.mask(N, L, M('ADD', ao.outputs['AO'], M('MULTIPLY', M('SUBTRACT', n(24, 5, .7), .5), .45)), .30, .88)); c = K.mix(N, L, M('MULTIPLY', d, .78), c, (.040, .031, .021))
    be = N.new('ShaderNodeBevel'); be.samples = 6; be.inputs['Radius'].default_value = .008; gn = N.new('ShaderNodeNewGeometry'); dt = Q._vm(N, L, 'DOT_PRODUCT', be.outputs[0], gn.outputs['True Normal']); dt = dt.node.outputs['Value'] if hasattr(dt, 'node') else dt; ew = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ADD', dt, M('MULTIPLY', M('SUBTRACT', n(30, 5, .7), .5), .12)), .90, .985)), .45); c = K.mix(N, L, ew, c, K.mix(N, L, 1, c, (1.75, 1.68, 1.55), 'MULTIPLY'))
    if soot: so = K.mask(N, L, M('ADD', _at(N, 'so'), M('MULTIPLY', M('SUBTRACT', n(9, 6, .7), .5), .9)), .22, .86); c = K.mix(N, L, M('MULTIPLY', so, .93), c, K.ramp(N, L, n(30, 5, .7), [(.32, (.026, .018, .012)), (.52, (.070, .049, .032)), (.70, (.150, .110, .074))]))
    h = M('ADD', M('ADD', M('MULTIPLY', n(170, 4, .7), .42), M('MULTIPLY', n(42, 6, .74), .9)), M('SUBTRACT', M('MULTIPLY', lc, .10), M('MULTIPLY', cr, .8 * crack))); r_ = .90
    if moss:
        k = K.mask(N, L, M('ADD', _at(N, 'ms'), M('ADD', M('MULTIPLY', M('SUBTRACT', n(17, 7, .78), .5), 1.35), M('MULTIPLY', M('SUBTRACT', n(150, 4, .7), .5), .60))), .42, .60); mc = K.ramp(N, L, M('ADD', M('MULTIPLY', n(21, 5, .7), .45), M('MULTIPLY', n(210, 4, .75), .55)), [(.34, (.015, .018, .004)), (.46, (.056, .063, .011)), (.57, (.134, .143, .029)), (.71, (.315, .312, .098))]); c = K.mix(N, L, M('MULTIPLY', k, .96), c, mc)
        fr = M('MULTIPLY', M('MULTIPLY', K.mask(N, L, M('ADD', _at(N, 'ms'), M('MULTIPLY', M('SUBTRACT', n(12, 6, .74), .5), 1.3)), .16, .52), M('SUBTRACT', 1, k)), .42); c = K.mix(N, L, fr, c, (.105, .108, .040)); h = M('ADD', M('MULTIPLY', h, M('SUBTRACT', 1, k)), M('MULTIPLY', M('ADD', M('MULTIPLY', n(260, 3, .7), 1.2), M('MULTIPLY', n(70, 4, .7), 1.3)), k))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = r_; B.inputs['Specular IOR Level'].default_value = .25; L.new(K.bump(N, L, h, .85, .0055), B.inputs['Normal']); return m


def bark_mat(name, cols=((.060, .042, .026), (.215, .172, .124), (.480, .420, .335)), moss=1., grey=.5, fs=1., tvk=.10):
    """粗老樹皮（lco 的 Z＝纖維方向）：縱裂的深溝、板塊、一層層剝開的邊、灰白地衣；ms 的地方發綠。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); off = N.new('ShaderNodeCombineXYZ'); tv = _at(N, 'tv'); L.new(M('MULTIPLY', tv, 17.), off.inputs[2]); L.new(M('MULTIPLY', tv, 5.), off.inputs[0]); q = Q._vm(N, L, 'ADD', _at(N, 'lco', True), off.outputs[0])
    p = Q._vm(N, L, 'ADD', q, Q._vm(N, L, 'MULTIPLY', Q._vm(N, L, 'SUBTRACT', Q.K_noise_col(N, L, q, 11), (.5, .5, .5)), (.030, .030, .030))); n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p); fz = lambda a, b: (a * fs, a * fs, b * fs)
    rg = n(1, 6, .72, fz(52, 9)); fi = n(1, 4, .7, fz(190, 26)); s = M('ADD', M('ADD', M('MULTIPLY', rg, .48), M('MULTIPLY', fi, .27)), M('MULTIPLY', n(1, 4, .6, fz(9, 5)), .25)); s = M('ADD', s, M('MULTIPLY', M('SUBTRACT', tv, .5), tvk)); c = K.ramp(N, L, s, [(.36, cols[0]), (.50, cols[1]), (.64, cols[2])])
    f1 = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1, 4, .55, fz(30, 2.4)), .5)), .0, .034)), K.mask(N, L, n(1, 3, .5, fz(12, 5)), .44, .58)); f2 = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1, 4, .6, fz(30, 26)), .5)), .0, .012)), .30); f = M('MAXIMUM', M('MAXIMUM', f1, f2), _at(N, 'fu')); c = K.mix(N, L, M('MULTIPLY', f, .84), c, (.022, .015, .009))
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(1, 4, .6, fz(14, 7)), .55, .68), .40), c, K.mix(N, L, 1, c, (1.35, .92, .62), 'MULTIPLY'))                              # 剛剝開、還帶紅褐的地方
    gy = M('MULTIPLY', K.mask(N, L, n(1, 5, .7, fz(16, 8)), .50, .64), grey); c = K.mix(N, L, gy, c, K.ramp(N, L, rg, [(.34, (.105, .090, .068)), (.66, (.500, .450, .365))])); lc = K.mask(N, L, M('ADD', M('MULTIPLY', n(24, 3, .5), .7), M('MULTIPLY', n(110, 4, .75), .3)), .60, .63); c = K.mix(N, L, M('MULTIPLY', lc, .45), c, (.45, .43, .33))
    k = K.mask(N, L, M('ADD', _at(N, 'ms'), M('ADD', M('MULTIPLY', M('SUBTRACT', n(16, 7, .78), .5), 1.5), M('MULTIPLY', M('SUBTRACT', n(130, 4, .7), .5), .8))), .44, .86); c = K.mix(N, L, M('MULTIPLY', k, .74 * moss), c, K.ramp(N, L, M('ADD', M('MULTIPLY', n(22, 5, .7), .5), M('MULTIPLY', n(180, 4, .75), .5)), [(.34, (.034, .034, .010)), (.50, (.112, .106, .034)), (.68, (.280, .258, .104))]))
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 10; ao.inputs['Distance'].default_value = .035; d = M('SUBTRACT', 1, K.mask(N, L, ao.outputs['AO'], .30, .88)); c = K.mix(N, L, M('MULTIPLY', d, .72), c, (.026, .018, .011)); L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .92; B.inputs['Specular IOR Level'].default_value = .2; L.new(K.bump(N, L, M('SUBTRACT', M('ADD', M('MULTIPLY', rg, 1.3), M('MULTIPLY', fi, .45)), M('MULTIPLY', f, .9)), .95, .0075), B.inputs['Normal']); return m


def clay_pot(name, cols=((.085, .042, .026), (.245, .118, .070), (.430, .255, .175)), bloom=.8, gloss=.62):
    """用久的陶香爐：紅褐陶土、火燒的黑斑、泛白的水漬，肩上一道道轆轤紋；so 的地方是香灰和煙。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeTexCoord').outputs['Object']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p)
    c = K.ramp(N, L, M('ADD', M('MULTIPLY', n(15, 6, .7), .6), M('MULTIPLY', n(90, 5, .7), .4)), [(.35, cols[0]), (.50, cols[1]), (.66, cols[2])]); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(9, 7, .76), .47, .62), .82), c, (.034, .021, .015))
    bl = M('MULTIPLY', K.mask(N, L, n(17, 7, .78), .53, .63), bloom); c = K.mix(N, L, M('MULTIPLY', bl, .62), c, K.ramp(N, L, n(60, 5, .7), [(.35, (.300, .205, .155)), (.68, (.560, .440, .365))])); so = K.mask(N, L, M('ADD', _at(N, 'so'), M('MULTIPLY', M('SUBTRACT', n(34, 6, .74), .5), .9)), .30, .82); c = K.mix(N, L, M('MULTIPLY', so, .72), c, K.ramp(N, L, n(50, 4, .7), [(.36, (.130, .095, .072)), (.66, (.330, .265, .220))])); L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = gloss; B.inputs['Specular IOR Level'].default_value = .4; z = K._sep_z(N, L, p); L.new(K.bump(N, L, M('ADD', M('ADD', n(60, 5, .7), M('MULTIPLY', M('SINE', M('MULTIPLY', z, 700.)), .035)), M('MULTIPLY', bl, .3)), .6, .0022), B.inputs['Normal']); return m


def incense_mat(name='QY09_Incense'):
    """燒剩的香腳：暗紅竹籤，頭上焦黑、一點白灰（tv＝沿長度）。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); L.new(K.ramp(N, L, _at(N, 'tv'), [(.0, (.150, .018, .014)), (.55, (.300, .036, .028)), (.72, (.060, .018, .013)), (.86, (.016, .012, .010)), (1., (.330, .300, .270))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85; return m


def grit_mat(name='QY09_Ash'):
    """香灰：淺灰，混著細細的黑炭屑和燒剩的紅渣。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeNewGeometry').outputs['Position']; n = lambda s, d, r: K.nz(N, L, s, d, r, None, p)
    c = K.ramp(N, L, M('ADD', M('MULTIPLY', n(60, 5, .7), .5), M('MULTIPLY', n(330, 3, .7), .5)), [(.36, (.095, .086, .077)), (.50, (.300, .280, .255)), (.66, (.560, .535, .500))]); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(260, 3, .7), .62, .68), .8), c, (.028, .021, .017)); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(190, 2, .6), .68, .72), .7), c, (.20, .040, .030)); L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .97; L.new(K.bump(N, L, n(220, 4, .7), .8, .003), B.inputs['Normal']); return m


# ============ 石頭 ============
def _grid_box(lo, hi, cell):
    """外殼格子：回傳 bmesh、每點的格座標。"""
    s = [hi[i] - lo[i] for i in range(3)]; n = [max(3, int(round(x / cell))) for x in s]; b = bmesh.new(); G = {}
    def at(i, j, k):
        if (i, j, k) not in G: G[i, j, k] = b.verts.new((lo[0] + s[0] * i / n[0], lo[1] + s[1] * j / n[1], lo[2] + s[2] * k / n[2]))
        return G[i, j, k]
    for a, u, w in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        for e in (0, n[a]):
            for i in range(n[u]):
                for j in range(n[w]):
                    q = []
                    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)): t = [0, 0, 0]; t[a], t[u], t[w] = e, i + di, j + dj; q.append(at(*t))
                    b.faces.new(q if e else q[::-1])
    return b


def block(name, lo, hi, seed, mat, cell=.018, r=.010, chip=.022, lump=.0040, ms=None, so=None, M=None, shape=None):
    """鑿過的石塊：四邊磨圓、一口一口缺角，面上三層起伏；ms(p, n) 長苔的地方鼓起一團團、so(p) 煙黑。shape(p)→p 先改外形。"""
    rr = random.Random(seed * 1.71); sd = V(rr.uniform(0, 50), rr.uniform(0, 50), rr.uniform(0, 50)); b = _grid_box(lo, hi, cell); tl, ml, sl = (b.verts.layers.float.new(k) for k in ('tv', 'ms', 'so')); tv = rr.random(); lo_, hi_ = Vector(lo), Vector(hi); mn = min(hi_ - lo_)
    for v in b.verts:
        p = v.co.copy(); R = min(mn * .42, r * (.55 + .9 * max(0, .5 + fb(p * 9 + sd, 1, 3))) + chip * max(0, fb(p * 13 + sd * 2, 1, 3) - .16) * 1.9 + chip * .8 * max(0, fb(p * 5 + sd * 3, 1, 2) - .22) * 2)
        c = V(*[max(lo_[i] + R, min(hi_[i] - R, p[i])) for i in range(3)]); d = p - c; n = d.normalized() if d.length > 1e-7 else V(0, 0, 1); p = c + n * R if d.length > 1e-7 else p
        p += n * (lump * fb(p * 6 + sd, 1, 3) + lump * .5 * fb(p * 21 + sd, 1, 3) + lump * .22 * abs(fb(p * 58 + sd, 1, 2))); q = max(0., min(1., ms(p, n))) if ms else 0.
        if q > .02: e = sm(q + .55 * fb(p * 24 + sd, 1, 3), .30, .75); p += n * e * (.0035 + .0065 * max(0, .5 + fb(p * 62 + sd, 1, 2)))
        v[tl] = tv; v[ml] = q; v[sl] = so(p) if so else 0.; v.co = shape(p) if shape else p
    o = K.mesh_obj(b, name, mat); Q.sharp_by_angle(o, 55)
    if M is not None: o.matrix_world = M
    return o


def stone_roof(name, top, bot, W, Y0, Y1, mat, seed, ms, nu=84, front=lambda x: 0., rn=.018):
    """一整塊鑿出來的弧形石頂：top(x, v)、bot(x, v)＝上下面的高（v 0 前 → 1 後），front(x)＝前緣退後多少。四邊收圓，苔在上面鼓成一團團。"""
    rr = random.Random(seed); sd = V(rr.uniform(0, 40), rr.uniform(0, 40), rr.uniform(0, 40)); b = bmesh.new(); tl, ml, sl = (b.verts.layers.float.new(k) for k in ('tv', 'ms', 'so')); nv, nb, ne = 36, 36, 6; rings = []
    us = [-1 + (1 - math.cos(math.pi / 2 * i / 5)) * .030 for i in range(5)] + [-.970 + 1.940 * i / nu for i in range(nu + 1)] + [1 - (1 - math.cos(math.pi / 2 * i / 5)) * .030 for i in range(4, -1, -1)]
    for iu, u in enumerate(us):
        x = u * W; e = max(0, (abs(u) - .970) / .030); sh = (1 - math.sqrt(max(0, 1 - e * e))) * .72; pts = []; mid = []; xx = max(-W * .999, min(W * .999, x))
        def P_(v, t):                                                                # t 0 底 → 1 頂
            a, c = bot(xx, v), top(xx, v); y = Y0 + front(xx) * (.35 + .65 * t) * (1 - v) + (Y1 - Y0) * v; mid.append(V(x, max(Y0 + .022, min(Y1 - .022, y)), (a + c) / 2)); return V(x, y, a + (c - a) * t)
        for j in range(nv + 1): pts.append(P_(j / nv, 1.))                          # 上面：前 → 後
        for j in range(1, ne): pts.append(P_(1., 1 - j / ne))
        for j in range(nb + 1): pts.append(P_(1 - j / nb, 0.))
        for j in range(1, ne): pts.append(P_(0., j / ne))
        m = len(pts); rad = []
        for j, p in enumerate(pts):                                                   # 前後的稜收圓
            rad.append(p + (mid[j] - p) * sh)
        for _ in range(3): rad = [rad[j] * .4 + (rad[j - 1] + rad[(j + 1) % m]) * .3 if (rad[j - 1] + rad[(j + 1) % m] - rad[j] * 2).length > .0016 else rad[j] for j in range(m)]
        rings.append([b.verts.new(p) for p in rad])
    for A, C in zip(rings, rings[1:]):
        for j in range(len(A)): b.faces.new((A[j], A[(j + 1) % len(A)], C[(j + 1) % len(A)], C[j]))
    i0 = nv + ne
    for E in (rings[0], rings[-1]):                                                  # 端面：上緣和下緣一對一接成一條，前後鼻子各補一片
        for j in range(nv): b.faces.new((E[j], E[j + 1], E[i0 + nb - j - 1], E[i0 + nb - j]))
        b.faces.new(E[nv:i0 + 1]); b.faces.new(E[i0 + nb:] + E[:1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces); b.normal_update(); tv = .5
    for v, p, n in [(v, v.co.copy(), v.normal.copy()) for v in b.verts]:
        p0 = p.copy(); p += n * (.0052 * fb(p * 6 + sd, 1, 3) + .0024 * fb(p * 22 + sd, 1, 3) + .0010 * abs(fb(p * 60 + sd, 1, 2))); q = max(0., min(1., ms(p0, n)))
        if q > .02: e = sm(q + .60 * fb(p0 * 17 + sd, 1, 4), .30, .72); p += n * e * (.0045 + .0120 * max(0, .45 + fb(p0 * 48 + sd, 1, 3)))
        v[tl] = tv; v[ml] = q; v[sl] = 0.; v.co = p
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); [setattr(f, 'use_smooth', True) for f in me.polygons]; Q.sharp_by_angle(o, 60); return o


# ============ 紙 ============
def paper(name, w, h, M, mat, seed, curls=(), nu=22, nv=24, torn=1., wave=.0035, th=.0009, tl_=None):
    """貼上去的紅紙：局部 X 寬、Z 高、−Y 朝外。邊緣撕得不齊；curls＝[(角 sx, sz, 從角量進來多深, 方向角, 捲的半徑, 最多轉幾度)] 翹起來捲過去，看得到米黃的紙背。"""
    rr = random.Random(seed); sd = rr.uniform(0, 60); g = P.G().layers('bk', 'ed', 'tv'); X = []
    def nt(t, k): q = V(t * 5.2 + sd, k * 7.7, 0); return torn * (.0045 * abs(fb(q, 1, 3)) * 2 + .016 * max(0, fb(q * 3.3, 1, 2) - .20) + .0035 * abs(fb(q * 9, 1, 2)))
    for sx, sz, d0, ang, r, mx in curls: a = math.radians(ang); X.append((V(sx * w / 2, 0, sz * h / 2), V(-sx * math.cos(a), 0, -sz * math.sin(a)), d0, r, math.radians(mx)))
    def S(u, v):
        x = -w / 2 + nt(v, 1) + (w - nt(v, 1) - nt(v, 2)) * u; z = -h / 2 + nt(u, 3) + (h - nt(u, 3) - nt(u, 4)) * v; p = V(x, -.0012 - wave * max(0, .35 + fb(V(x * 9 + sd, z * 9, 1), 1, 3)) - .0007 * fb(V(x * 40, z * 40, sd), 1, 2), z)
        for C, n, d0, r, mx in X:
            d = d0 * (1 + .25 * fb(V((p - C).cross(n).y * 12, sd, 0), 1, 2)) - (V(p.x, 0, p.z) - V(C.x, 0, C.z)).dot(n)
            if d > 0: t = min(d / r, mx); e = max(0, d - r * mx); p += n * (d - r * math.sin(t) - e * math.cos(mx)) + V(0, -(r * (1 - math.cos(t)) + e * math.sin(mx)), 0)
        return p
    G_ = {}; e = .004; D = [V(0, 0, 0)] * 0
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv; p = S(u, v); a = S(min(1, u + e), v) - S(max(0, u - e), v); c = S(u, min(1, v + e)) - S(u, max(0, v - e)); n = a.cross(c); n = n.normalized() if n.length > 1e-12 else V(0, -1, 0); q = min(u, 1 - u) * w, min(v, 1 - v) * h; ed = 1 - sm(min(q), .0, .014)
            for s_ in (0, 1): G_[s_, i, j] = g.v(p + n * (th * (.5 - s_)), bk=float(s_), ed=ed, tv=.5)
    for j in range(nv):
        for i in range(nu):                                                          # 正反兩層用同一條對角線切三角形，不然凹凸的地方會互相穿過去、冒出白點
            for q in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))): g.f(*(G_[0, *k] for k in q)); g.f(*(G_[1, *k] for k in q[::-1]))
    bd = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    for a, c in zip(bd, bd[1:] + bd[:1]): g.f(G_[1, *a], G_[1, *c], G_[0, *c], G_[0, *a])
    me = bpy.data.meshes.new(name); g.bm.to_mesh(me); g.bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); [setattr(f, 'use_smooth', True) for f in me.polygons]; o.matrix_world = M; Q.sharp_by_angle(o, 60); return o


# ============ 香爐 ============
def pot(name, c, prof, mat, seed, n=40, wob=.02, so=None, feet=None):
    """轆轤拉的爐身：prof＝[(半徑, 高)…] 外 → 口 → 內；feet＝(幾隻腳, 腳離中心, 寬, 高, 起始角)。"""
    rr = random.Random(seed); sd = rr.uniform(0, 40); b = bmesh.new(); tl, sl, ml = (b.verts.layers.float.new(k) for k in ('tv', 'so', 'ms')); rings = []
    for i, (r, z) in enumerate(prof):
        ring = [];
        for k in range(1 if r < 1e-5 else n):
            a = math.tau * k / n; q = r * (1 + wob * fb(V(math.cos(a) * 1.2 + sd, math.sin(a) * 1.2, z * 6), 1, 2) + wob * .35 * fb(V(math.cos(a) * 5, math.sin(a) * 5 + sd, z * 60), 1, 2)); v = b.verts.new((q * math.cos(a), q * math.sin(a), z)); v[tl] = .5; v[sl] = so(i / (len(prof) - 1), z) if so else 0.; ring.append(v)
        rings.append(ring)
    for A, C in zip(rings, rings[1:]):
        if len(A) == 1: [b.faces.new((A[0], C[(k + 1) % n], C[k])) for k in range(n)]
        elif len(C) == 1: [b.faces.new((A[k], A[(k + 1) % n], C[0])) for k in range(n)]
        else: [b.faces.new((A[k], A[(k + 1) % n], C[(k + 1) % n], C[k])) for k in range(n)]
    if feet:
        m, R, w, h, a0 = feet
        for i in range(m):
            a = a0 + math.tau * i / m; d = V(math.cos(a), math.sin(a), 0); s = V(-d.y, d.x, 0); rg = []
            for z, k, o_ in ((h * 1.75, 1.35, -.10), (h * 1.2, 1.20, .02), (h * .75, .95, .12), (h * .35, .84, .12), (.004, .92, .10), (0., .80, .10)): rg.append([b.verts.new(d * (R + o_ * w + math.cos(t) * w * k * .46) + s * math.sin(t) * w * k * .52 + V(0, 0, z)) for t in (math.tau * q / 10 for q in range(10))])
            for A, C in zip(rg, rg[1:]): [b.faces.new((A[k], A[(k + 1) % 10], C[(k + 1) % 10], C[k])) for k in range(10)]
            b.faces.new(rg[-1])
            for ring in rg:
                for v in ring: v[tl] = .5
    bmesh.ops.recalc_face_normals(b, faces=b.faces); o = K.mesh_obj(b, name, mat); o.location = c; Q.sharp_by_angle(o, 50); return o


def ash(name, c, r, mat, seed, h=.008):
    """爐裡的香灰：中間鼓、坑坑疤疤。"""
    g = P.G().layers('tv'); n = 22; cen = g.v(V(0, 0, h), tv=.5); last = None
    for k in (.18, .36, .54, .70, .85, 1.):
        ring = [g.v(V(r * k * math.cos(a), r * k * math.sin(a), h * (1 - k * k) + .0032 * fb(V(math.cos(a) * k * r * 70 + seed, math.sin(a) * k * r * 70, 0), 1, 3) * (k < 1)), tv=.5) for a in (math.tau * i / n for i in range(n))]
        for i in range(n): g.f(*((cen, ring[i], ring[(i + 1) % n]) if last is None else (last[i], ring[i], ring[(i + 1) % n], last[(i + 1) % n])))
        last = ring
    o = g.obj(name, mat); Q.face_up(o); o.location = c; return o


def sticks(name, items, mat, r=.0026):
    """燒剩的香腳：items＝[(根部, 頂端)…]。"""
    g = P.G().layers('tv')
    for a, b_ in items:
        a, b_ = Vector(a), Vector(b_); d = (b_ - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); rg = []
        for t, k in ((0, 1.), (.5, .97), (.72, .95), (.86, .86), (1., .55)): rg.append([g.v(a.lerp(b_, t) + (u * math.cos(q) + w * math.sin(q)) * r * k, tv=t) for q in (math.tau * i / 6 for i in range(6))])
        g.loft(rg); g.f(*rg[-1])
    return g.obj(name, mat)


# ============ 樹皮 ============
def shake(name, w, l, t, M, mat, seed, nu=8, nv=7, ms=0., arch=0., tear=1., ends=1.):
    """一片厚樹皮瓦：局部 X 寬、Y 長（−Y 是露出來的下緣）、+Z 朝上。輪廓一口一口缺，面上有板塊起伏，厚薄不一。"""
    rr = random.Random(seed * 2.3); sd = rr.uniform(0, 70); tv = rr.random(); g = P.G().layers('tv', 'ms'); lay = g.bm.verts.layers.float_vector.new('lco'); V_ = {}; tk = [rr.uniform(-.5, .5) for _ in range(2)]
    jx = [[.10 * fb(V(sd, j * .9, s), 1, 2) for j in range(nv + 1)] for s in (1, 2)]; jl = [(rr.choice((0, .02, .05, .09, .14)) * rr.uniform(.5, 1) * tear) for _ in range(nu + 1)]; ju = [rr.uniform(0, .05) for _ in range(nu + 1)]
    for s_ in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu * 2 - 1, j / nv; ed = i in (0, nu) or j in (0, nv); x = u * w / 2 * (1 + (jx[0][j] if u < 0 else jx[1][j])); y = (v - .5) * l + l * (jl[i] * max(0, 1 - v * 2.2) - ju[i] * max(0, v * 2.2 - 1.2)) * ends
                th = t * (.62 if ed else 1.) * (1 + .5 * fb(V(x * 26 + sd, y * 26, s_), 1, 2)); z = arch * (1 - u * u) + tk[0] * t * u * .8 + (th / 2 if s_ else -th / 2) + (.0042 * fb(V(x * 46 + sd, y * 19, 3), 1, 3) + .0030 * round(1.6 * fb(V(x * 21 + sd, y * 13, 7), 1, 2)) if s_ else 0)
                q = g.v((x, y, z), tv=tv, ms=max(0., min(1., ms + .75 * fb(V(x * 11 + sd, y * 11, 5), 1, 2))) if s_ else 0.); q[lay] = (x, z, y); V_[s_, i, j] = q
    for j in range(nv):
        for i in range(nu): g.f(V_[1, i, j], V_[1, i + 1, j], V_[1, i + 1, j + 1], V_[1, i, j + 1]); g.f(V_[0, i, j + 1], V_[0, i + 1, j + 1], V_[0, i + 1, j], V_[0, i, j])
        g.f(V_[0, 0, j], V_[1, 0, j], V_[1, 0, j + 1], V_[0, 0, j + 1]); g.f(V_[1, nu, j], V_[0, nu, j], V_[0, nu, j + 1], V_[1, nu, j + 1])
    for i in range(nu): g.f(V_[0, i, 0], V_[0, i + 1, 0], V_[1, i + 1, 0], V_[1, i, 0]); g.f(V_[1, i, nv], V_[1, i + 1, nv], V_[0, i + 1, nv], V_[0, i, nv])
    o = g.obj(name, mat, True, M); Q.sharp_by_angle(o, 48); return o


def trunk(name, ctl, mat, seed, knots=(), nu=84, ds=.012, twist=2.6, ms=None, furrow=.012):
    """歪扭的老樹幹：ctl＝[(x, y, z, 半徑)…]。皮縱裂成一條條，溝順著樹身轉；knots＝[(沿長度 0–1, 角度, 大小)] 樹瘤和斷枝疤。"""
    sd = random.Random(seed).uniform(0, 60); T = BP.smooth_path([V(*c[:3]) for c in ctl], 10); R = [q.x for q in BP.smooth_path([V(c[3], 0, 0) for c in ctl], 10)]; acc = [0.]
    for a, b_ in zip(T, T[1:]): acc.append(acc[-1] + (b_ - a).length)
    Ln = acc[-1]; n = int(Ln / ds); g = P.G().layers('tv', 'ms', 'fu'); lay = g.bm.verts.layers.float_vector.new('lco'); rings = []; u = V(1, 0, 0)
    for i in range(n + 1):
        s = Ln * i / n; k = max(0, min(len(T) - 2, next((q for q in range(len(acc) - 1) if acc[q + 1] >= s), len(T) - 2))); f = (s - acc[k]) / max(1e-6, acc[k + 1] - acc[k]); c = T[k].lerp(T[k + 1], f); r0 = R[k] + (R[k + 1] - R[k]) * f; d = (T[min(k + 2, len(T) - 1)] - T[max(k - 1, 0)]).normalized(); u = (u - d * u.dot(d)).normalized(); w = d.cross(u); t = s / Ln; ring = []
        for q in range(nu):
            a = math.tau * q / nu; b_ = a + twist * s; ca, sa = math.cos(b_), math.sin(b_); lob = .09 * fb(V(ca * 1.1 + sd, sa * 1.1, s * 2.2), 1, 2); wv = .22 * fb(V(ca * 2, sa * 2 + sd, s * 7), 1, 2); cb, sb = math.cos(b_ + wv), math.sin(b_ + wv); e = fb(V(cb * 3.0 + sd, sb * 3.0, s * 1.5), 1, 2); fu = 1 - sm(abs(e), .0, .11); e2 = fb(V(cb * 4.6, sb * 4.6 + sd, s * 3.0), 1, 2); fu = max(fu, .72 * (1 - sm(abs(fb(V(cb * 4.4, sb * 4.4 + sd * 2, s * 2.6), 1, 2)), .0, .085)))
            r = r0 * (1 + lob) - furrow * 1.25 * fu + furrow * .85 * e2 + .0016 * fb(V(ca * 7, sa * 7 + sd, s * 17), 1, 2); r += r0 * .16 * (1 - sm(t, 0, .22)) * max(0, .3 + 1.6 * fb(V(ca * 1.6 + sd, sa * 1.6, 0), 1, 2))
            for kt, ka, kz in knots: x_ = ((t - kt) * Ln / kz) ** 2 + (P.adiff(a, ka) * r0 / kz) ** 2; r += kz * (.62 * math.exp(-x_ * 1.1) - .46 * math.exp(-x_ * 5.5))
            p = c + (u * math.cos(a) + w * math.sin(a)) * r; v = g.v(p, tv=.5, fu=.80 * fu ** 2, ms=max(0., min(1., ms(p, t))) if ms else 0.); v[lay] = (ca * r0, sa * r0, s); ring.append(v)
        rings.append(ring)
    g.loft(rings); g.f(*rings[0][::-1]); g.f(*rings[-1]); o = g.obj(name, mat); Q.sharp_by_angle(o, 60); return o


def gusset(name, poly, w, M, mat, seed, ch=.004):
    """三角托木：poly＝局部（y, z）輪廓、X＝厚，木紋沿局部 Z；稜邊倒一點角。"""
    rr = random.Random(seed); sd = rr.uniform(0, 50); g = P.G().layers('tv'); tv = rr.random(); cen = sum((V(0, *q) for q in poly), V(0, 0, 0)) / len(poly); pts = []
    for a, b_ in zip(poly, poly[1:] + poly[:1]):
        n = max(2, int(math.dist(a, b_) / .028)); pts += [V(0, a[0] + (b_[0] - a[0]) * i / n, a[1] + (b_[1] - a[1]) * i / n) for i in range(n)]
    rings = [[g.v(V(x, 0, 0) + cen + (p - cen) * (1 - k * ch / max(.01, (p - cen).length)) + V(0, .0012 * fb(p * 40 + V(sd, x * 9, 0), 1, 2), .0012 * fb(p * 40 + V(0, sd, x * 9), 1, 2)), tv=tv) for p in pts] for x, k in ((-w / 2, 1.), (-w / 2 + ch, 0.), (0, 0.), (w / 2 - ch, 0.), (w / 2, 1.))]
    g.loft(rings); g.f(*rings[0][::-1]); g.f(*rings[-1]); o = g.obj(name, mat, True, M); Q.sharp_by_angle(o, 32); return o
