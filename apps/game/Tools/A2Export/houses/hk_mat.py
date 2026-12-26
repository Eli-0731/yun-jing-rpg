# A2 房屋材質（12/26 重做）：剝落灰泥牆、青苔筒瓦、老木頭、陶、布、石
import bpy, math
R0 = 'D:/chengtian/4-素材與快取/'; PV = R0 + 'polyhaven-village/'; PG = R0 + 'polyhaven-ground/'


class MB:
    """小節點工具"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.N, s.L = s.m.node_tree.nodes, s.m.node_tree.links
        s.B = next(n for n in s.N if n.type == 'BSDF_PRINCIPLED'); s.tc = s.N.new('ShaderNodeTexCoord'); s.pos = s.tc.outputs['Object']; s.uv = s.tc.outputs['UV']

    def set(s, i, v):
        if hasattr(v, 'links'): s.L.new(v, i)
        else: i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and i.type == 'RGBA' else v

    def img(s, p, size, cs='sRGB', uv=False):
        mp = s.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; s.L.new(s.uv if uv else s.pos, mp.inputs['Vector'])
        t = s.N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = cs; s.L.new(mp.outputs[0], t.inputs['Vector'])
        if not uv: t.projection = 'BOX'; t.projection_blend = .25
        return t.outputs['Color']

    def mix(s, f, a, b, mode='MIX'):
        m = s.N.new('ShaderNodeMixRGB'); m.blend_type = mode; s.set(m.inputs[0], f); s.set(m.inputs[1], a); s.set(m.inputs[2], b); return m.outputs[0]

    def mul(s, a, b): return s.mix(1., a, b, 'MULTIPLY')

    def at(s, n): q = s.N.new('ShaderNodeAttribute'); q.attribute_name = n; return q.outputs['Fac']

    def nz(s, sc, det=5, st=(1, 1, 1)):
        mp = s.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; s.L.new(s.pos, mp.inputs[0])
        n = s.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; s.L.new(mp.outputs[0], n.inputs['Vector']); return n.outputs['Fac']

    def ma(s, op, a, b=0.): m = s.N.new('ShaderNodeMath'); m.operation = op; s.set(m.inputs[0], a); s.set(m.inputs[1], b); return m.outputs[0]

    def rng(s, v, a, b, c=0., d=1.):
        m = s.N.new('ShaderNodeMapRange'); s.L.new(v, m.inputs['Value']); m.interpolation_type = 'SMOOTHSTEP'
        for k, x in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d)): m.inputs[k].default_value = x
        return m.outputs[0]

    def z(s): n = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(s.pos, n.inputs[0]); return n.outputs['Z']

    def bump(s, h, st, d):
        b = s.N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = st; b.inputs['Distance'].default_value = d; s.L.new(h, b.inputs['Height']); s.L.new(b.outputs[0], s.B.inputs['Normal'])

    def col(s, c, r=.85): s.L.new(c, s.B.inputs['Base Color']); s.set(s.B.inputs['Roughness'], r)


def mat_wall():
    """頂點屬性 pl：1＝灰泥、0＝露出的黃土"""
    m = MB('HK_Wall'); z = m.z(); sc = m.img(PV + 'rough_plaster_broken_diff_2k.png', 1.9)
    pla = m.mul(m.mix(.45, sc, (.62, .60, .56)), (.84, .77, .62)); pla = m.mix(m.rng(m.nz(.9, 6), .48, .74, 0, .55), pla, m.mul(pla, (.80, .66, .46)))
    pla = m.mix(m.rng(m.nz(3.2, 5, (1, 1, .12)), .52, .74, 0, .42), pla, m.mul(pla, (.62, .50, .36)))      # 往下流的水痕
    mud = m.img(PG + 'brown_mud_02_diff_2k.png', 1.3)
    clay = m.mix(m.rng(m.nz(2.4, 6), .35, .68), m.mix(.55, m.mul(mud, (2.3, 1.50, .72)), (.165, .100, .040)), m.mix(.55, m.mul(mud, (3.0, 2.08, 1.05)), (.250, .162, .070)))
    e = m.at('pl'); c = m.mix(m.rng(m.ma('ADD', e, m.ma('MULTIPLY', m.ma('SUBTRACT', m.nz(48, 3), .5), .35)), .45, .55), clay, pla)
    rim = m.ma('MULTIPLY', m.rng(e, .15, .5), m.rng(e, .95, .55)); c = m.mix(m.ma('MULTIPLY', rim, .85), c, m.mul(c, (.36, .26, .17)))
    lo = m.rng(m.ma('ADD', z, m.ma('MULTIPLY', m.ma('SUBTRACT', m.nz(1.6, 5), .5), .9)), 1.05, .10)       # 牆腳髒、長青苔
    c = m.mix(m.ma('MULTIPLY', lo, .62), c, m.mul(c, (.50, .42, .26))); c = m.mix(m.ma('MULTIPLY', lo, m.rng(m.nz(5, 5), .55, .70, 0, .55)), c, (.090, .105, .022))
    m.col(c, .93); m.bump(m.ma('ADD', m.img(PV + 'rough_plaster_broken_disp_2k.png', 1.9, 'Non-Color'), m.ma('MULTIPLY', m.nz(42, 4), .45)), .55, .018); return m.m


def mat_tile():
    m = MB('HK_Tile'); t = m.at('tone'); n = m.nz(1.1, 6); b = m.mix(t, (.019, .018, .018), (.062, .054, .046))
    b = m.mix(m.rng(m.nz(14, 5), .46, .72, 0, .6), b, m.mul(b, (1.9, 1.6, 1.25))); b = m.mix(m.rng(m.nz(5.5, 6), .58, .70, 0, .55), b, (.105, .095, .078))
    mo = m.rng(m.ma('ADD', m.ma('MULTIPLY', m.at('mo'), .42), m.ma('ADD', m.ma('MULTIPLY', n, .75), m.ma('MULTIPLY', m.nz(8, 5), .45))), .90, 1.10)
    b = m.mix(m.ma('MULTIPLY', mo, .88), b, m.mix(m.nz(24, 3), (.036, .046, .008), (.135, .130, .018))); m.col(b, .86)
    m.bump(m.ma('ADD', m.nz(30, 5), m.ma('MULTIPLY', m.ma('MULTIPLY', m.nz(70, 2), mo), 1.4)), .55, .010); return m.m


def mat_wood(name='HK_Wood', k=.62):
    """老木頭：UV u 橫向、v 順紋（公尺）。順紋細絲、寬窄年輪、裂縫、節疤、風化灰"""
    m = MB(name)
    def g(su, sv, det=5, dist=0., off=0.):
        mp = m.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (su, sv, 1); mp.inputs['Location'].default_value = (off, off * .37, 0); m.L.new(m.uv, mp.inputs[0]); n = m.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = det; n.inputs['Distortion'].default_value = dist; m.L.new(mp.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
    fine, ring, crk, big = g(150, 5, 4), g(26, .75, 5, .6, 3.), g(38, .85, 3, .3, 9.), g(5, .8, 5, .5, 5.)
    v = m.N.new('ShaderNodeTexVoronoi'); mp = m.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4.2, 1.15, 1); m.L.new(m.uv, mp.inputs[0]); m.L.new(mp.outputs[0], v.inputs['Vector']); v.inputs['Scale'].default_value = 1; knot = m.rng(v.outputs['Distance'], .125, .04)
    t = m.ma('ADD', m.ma('MULTIPLY', ring, .62), m.ma('MULTIPLY', fine, .38)); c = m.mix(m.rng(t, .36, .64), (.052 * k, .029 * k, .015 * k), (.200 * k, .120 * k, .064 * k)); c = m.mix(m.rng(big, .42, .68, 0, .55), c, m.mul(c, (1.45, 1.42, 1.38)))
    c = m.mix(m.at('tone'), m.mul(c, (.66, .61, .56)), m.mul(c, (1.34, 1.30, 1.24))); c = m.mix(m.rng(m.nz(1.7, 6), .50, .74, 0, .45), c, m.mix(.5, m.mul(c, (.80, .84, .88)), (.066, .058, .047)))       # 日曬灰
    ck = m.rng(crk, .655, .70); c = m.mix(m.ma('MULTIPLY', ck, .85), c, (.012, .008, .005)); c = m.mix(m.ma('MULTIPLY', knot, .75), c, (.030, .016, .008))
    c = m.mix(m.rng(m.ma('ADD', m.z(), m.ma('MULTIPLY', m.nz(3, 4), .5)), .85, .25, 0, .55), c, m.mul(c, (.45, .43, .34))); m.col(c, .80)
    h = m.ma('ADD', m.ma('MULTIPLY', t, .55), m.ma('MULTIPLY', ck, -1.1)); m.bump(m.ma('ADD', h, m.ma('MULTIPLY', knot, .35)), .60, .009); return m.m


def mat_slab():
    """石板、砌石：花崗岩顆粒，青苔只長在縫邊和低處"""
    TX = 'D:/chengtian/tooling/textures/'; m = MB('HK_Slab'); a = m.img(TX + 'Rock001/Rock001_2K-JPG_Color.jpg', .7); b = m.img(TX + 'Granite002B/Granite002B_2K-JPG_Color.jpg', .8)
    c = m.mix(.5, m.mul(a, (.44, .38, .29)), m.mul(b, (.33, .285, .22))); c = m.mix(m.at('tone'), m.mul(c, (.72, .71, .70)), m.mul(c, (1.22, 1.18, 1.10))); c = m.mix(m.rng(m.nz(2.1, 6), .45, .72, 0, .55), c, m.mul(c, (.52, .47, .38)))
    mo = m.rng(m.ma('ADD', m.ma('MULTIPLY', m.nz(1.4, 6), .75), m.ma('MULTIPLY', m.nz(11, 5), .35)), .635, .73); lo = m.rng(m.z(), .55, .0, .28, 1.); mo = m.ma('MULTIPLY', mo, lo); c = m.mix(m.ma('MULTIPLY', mo, .85), c, m.mix(m.nz(26, 3), (.034, .046, .008), (.120, .125, .020)))
    m.col(c, .90); m.bump(m.ma('ADD', m.nz(17, 7), m.ma('ADD', m.ma('MULTIPLY', m.nz(75, 3), .35), m.ma('MULTIPLY', mo, .4))), .55, .014); return m.m


def mat_plain(name, c0, c1, sc=6, rough=.7, bump=.3, d=.008, spec=.5):
    m = MB(name); m.col(m.mul(m.mix(m.nz(sc, 6), c0, c1), m.mix(m.at('tone'), (.7, .7, .7), (1.25, 1.25, 1.25))), rough); m.bump(m.nz(sc * 7, 4), bump, d); m.B.inputs['Specular IOR Level'].default_value = spec; return m.m


def mat_cloth(name, img):
    m = MB(name); t = m.N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img, check_existing=True); m.L.new(m.uv, t.inputs[0])
    m.col(m.mix(m.rng(m.nz(2.5, 6), .45, .75, 0, .4), t.outputs[0], m.mul(t.outputs[0], (.55, .50, .46))), .95); m.L.new(t.outputs['Alpha'], m.B.inputs['Alpha']); m.bump(m.nz(260, 2), .35, .002); return m.m


def mat_glow(name, c, s):
    m = MB(name); m.B.inputs['Base Color'].default_value = (*c, 1); m.B.inputs['Emission Color'].default_value = (*c, 1); m.B.inputs['Emission Strength'].default_value = s; return m.m


def mat_stone():
    if 'A2_Boulder' not in bpy.data.materials:
        with bpy.data.libraries.load(R0 + 'a2-plan/boulder_lib.blend', link=False) as (a, b): b.materials = ['A2_Boulder']
    return bpy.data.materials['A2_Boulder']


def mat_logend():
    m = MB('HK_LogEnd'); r = m.at('rr'); w = m.ma('SINE', m.ma('ADD', m.ma('MULTIPLY', r, 24.), m.ma('MULTIPLY', m.nz(9, 3), 7.)))
    c = m.mix(m.rng(w, -.3, .6), (.050, .024, .009), (.190, .108, .046)); c = m.mix(m.rng(r, .86, .97), c, (.050, .030, .016)); c = m.mul(c, m.mix(m.at('tone'), (.6, .6, .6), (1.2, 1.15, 1.05))); m.col(c, .9); m.bump(w, .25, .003); return m.m


def mat_bark():
    return mat_plain('HK_Bark', (.040, .026, .016), (.115, .078, .046), 16, .95, .9, .02)
