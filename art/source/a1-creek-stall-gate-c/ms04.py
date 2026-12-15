"""MS04 bamboo rack stall (C's 11/28 A1 pack, batch B; concept 3, right), on Josh's village-houses-b kit.

Work pack: 2.5 x 1 x 2 m; bamboo poles lashed into a rack, bundles of herbs hung from a top cross pole, bamboo trays on a shelf below.
Three-view: art/references/MS04/MS04-cand-2.png. Origin: footprint centre at ground level; the front (the side customers stand at)
faces -Y.

Frame: four upright culms, a top front pole running past the uprights (the hanging pole), top side and back poles, two shelf levels
(0.8 m and 0.2 m) each a pair of side bearers and front/back rails with split-bamboo slats across, two crossed braces at the back;
every joint lashed with hemp (cr_parts xlash / lash). Shelf: three round split-bamboo trays (vh_court.bamboo_tray laid flat) holding
red beans, millet and sliced dried root; below, two split-bamboo baskets (vh_court.bamboo_basket), one under a cloth.
Hanging: tied bundles of dried herbs upside down on short cords (green leafy sprigs, yellow-flowered sprigs, lavender spikes),
strings of dried red chillies and, on MS04_03, bunches of dried corn.
MS04_01 follows the three-view; MS04_02 herbs only; MS04_03 chillies and corn; MS04_04 after the market (half empty, a tray stood up).
Materials: Josh's bamboo culm (cr_mats culm), split bamboo, tray and basket weaves, hemp twine (vh_court palette), the vl_lived
chilli and corn colours; one 1024 atlas.
"""
import math, random
from mathutils import Vector
from ti_core import S, cyl, lathe, sphere, socket, tube, xf, T, RZ, RX, mesh
from cr_parts import pole as kit_pole, set_attr_list, xlash, lash, sheet, rbox
import fr_parts as FP
import ti_mats as tm
from photo_tex import photo_wood, photo_stone   # v002: photo-scanned wood / stone over the kit materials
import cr_mats as cm
import mk_mats as mm
import vh_court as vc

XL, YD, H = 2.5, 1.0, 2.0
PX, PY = 1.17, .42             # upright centres
RU = .038                      # upright radius
Z_SHELF, Z_LOW = .80, .20      # shelf tops
Z_HANG = 1.90                  # hanging pole axis
V = {}
# r2 (12-13, #165 review, MS04_01 first): culms 6-8 cm like concept 3 (v001's rails, bearers and slats read as twigs), bigger trays heaped into
# mounds with grains spilt round them, big baskets and bulging sacks below and on the ground, seven broad herb bundles and two strings of chillies on the pole
SZ_V1 = dict(RU=.038, hang=.032, top=.026, bear=.022, rail=.02, slat=.012, brace=.02, slats=(11, 9), tray=.33, heap=.05, stems=(14, 16), Ls=(.46, .56))
SZ_R2 = dict(RU=.043, hang=.039, top=.034, bear=.032, rail=.030, slat=.017, brace=.028, slats=(9, 7), tray=.375, heap=.17, stems=(22, 26), Ls=(.52, .66))
SZ = dict(SZ_V1)
VAR = {
    1: dict(hang='HYLCHYLHC', trays=('bean', 'millet', 'root'), baskets=2, cloth=True, r2=True),   # r2 (12-13, #165): see SZ_R2
    2: dict(hang='HYLHHYLHY', trays=('root', 'herb', 'millet'), baskets=1, cloth=False),
    3: dict(hang='CCNHCNCYC', trays=('bean', 'chilli', 'millet'), baskets=2, cloth=True),
    4: dict(hang='H.L..Y..C', trays=('stood', 'root', None), baskets=1, cloth=False),
}


def palette():
    P = {}
    P['culm'] = cm.culm('Rack_Culm', green=(.11, .095, .035), straw=(.34, .24, .095), mud_h=.12)
    P['split'] = mm.bamboo('Split_Bamboo_Hoop', green=(.09, .085, .05), straw=(.3, .24, .14))
    P['hoop'] = P['split']
    # v002: photo fibre along the culms and split bamboo (a stretched wood fibre: the bamboo photo sets are whole culm walls)
    photo_wood(P['culm'], 'Wood059', along=1.2, across=.12, contrast=.8, sat=0., rough=.35, bump=.3, bump_dist=.0015, end=.1)
    photo_wood(P['split'], 'Wood059', along=1.0, across=.1, contrast=.7, sat=0., rough=.3, bump=.25, bump_dist=.0012, end=.1)
    P['weave_tray'] = mm.weave('Tray_Weave', (.41, .3, .145), (.105, .072, .036), reed=.012, block=.036, green_cast=.18, wobble=.006, strip_var=.42)
    P['weave_basket'] = mm.weave('Basket_Weave', (.34, .24, .115), (.13, .088, .042), reed=.016, block=.03, plain=True, green_cast=.04, wobble=.004)
    P['twine'] = mm.hemp('Hemp_Twine', (.2, .14, .065), twist=220.0)
    P['cord'] = tm.plain('Dark_Cord', (.07, .05, .03), rough=.9, noise=.4, scale=60.)
    P['leaf'] = cm.weed_leaf('Dried_Herb_Leaf', (.045, .06, .025), (.12, .15, .06), (.2, .21, .1))
    P['leaf2'] = cm.weed_leaf('Dried_Herb_Leaf_Pale', (.08, .09, .035), (.18, .2, .09), (.28, .27, .13))
    P['stem'] = tm.plain('Herb_Stem', (.11, .1, .045), rough=.8, noise=.3)
    P['lavender'] = tm.plain('Lavender_Spike', (.2, .13, .3), rough=.85, noise=.55, scale=90.)
    P['yellow'] = tm.plain('Yellow_Flower', (.55, .42, .08), rough=.8, noise=.5, scale=80.)
    P['chilli'] = tm.plain('Dried_Chilli', (.42, .035, .016), rough=.38, noise=.45, scale=30.)
    P['chilli_stem'] = tm.plain('Chilli_Stem', (.07, .07, .025), rough=.7, noise=.3)
    P['corn'] = tm.plain('Dried_Corn', (.66, .27, .025), rough=.5, noise=.4, scale=55.)
    P['husk'] = cm.paper('Corn_Husk', base=(.44, .36, .2), edge=(.27, .19, .09), age=.4)
    P['bean'] = tm.plain('Red_Beans', (.12, .03, .022), rough=.32, noise=.8, scale=260., bump=.9)
    P['millet'] = tm.plain('Millet', (.5, .36, .1), rough=.7, noise=.7, scale=380., bump=.9)
    P['root'] = tm.plain('Root_Slice', (.5, .43, .3), rough=.75, noise=.5, scale=40.)
    P['cloth'] = cm.canvas('Basket_Cloth', base=(.36, .3, .2), stain=(.15, .1, .05))
    P['grass'] = cm.weed_leaf('Foot_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    if V.get('r2'):
        r2_materials(P)
    return P


def _out_color(g):
    ci = g.n['OUT_COLOR'].inputs[0]
    return ci, ci.links[0].from_socket


def pole(*args, **kw):
    o = kit_pole(*args, **kw)
    if not V.get('r2'):
        return o
    # Each internode gets one bamboo skin, never the spaces between adjacent poles.
    seg = kw.get('seg', 20)
    samples = o.data.attributes['bam'].data
    rings = [samples[i].vector.copy() for i in range(0, len(samples)-2*seg, seg)]
    nodes = [v.y for v in rings if v.x < .002]
    gap = kw.get('node_gap', .36)
    nodes = ([nodes[0]-gap] + nodes + [nodes[-1]+gap]) if nodes else [0., gap]
    strips = ((108,277,539), (140,184,442), (75,169,426), (43,248,511))
    uv = []
    for h in rings + [rings[-1]]*2:
        k = min(sum(z < h.y for z in nodes), len(nodes)-1)
        k = max(1,k)
        t = (h.y-nodes[k-1]) / (nodes[k]-nodes[k-1])
        x, y0, y1 = strips[int(h.z*4)%4]
        for j in range(seg):
            u = x + 12.5*math.cos(math.tau*(j/seg+h.z))
            uv.append((u/768, 1-(y0+t*(y1-y0))/768, 0.))
    set_attr_list(o, 'skin_uv', uv)
    o['uvw'] = 2.5 if args[0].startswith(('Hang_', 'Upright')) else 1.2
    return o


def bamboo_skin(mat):
    import photo_tex as pt
    g = tm.G(mat)
    uv = g.attr('skin_uv')
    c, mean = pt._image('Bamboo001C', 'Color')
    r, rm = pt._image('Bamboo001C', 'Roughness', False)
    h, _ = pt._image('Bamboo001C', 'Displacement', False)
    ratio = pt._ratio(g, pt._tex(g,c,uv), mean, 1.45, .55)
    pt._apply(g, ratio, pt._tex(g,r,uv), rm, pt._tex(g,h,uv), None, .48, .32, .0015)
    ci, col = _out_color(g)
    g.link(g.mul(1.,col,(1.35,1.05,.70)),ci)


def r2_materials(P):
    """r2 (#165): sun-aged colours with reasons. Culms grey-yellow with a little green, each pole its own shade (the kit's per-pole
    'bam' z), darker nodes, a polished band where hands grab the uprights (0.9-1.4 m); tray and basket bottoms darker (they sat on damp
    ground); the hemp dirty; the herbs dried to yellow-brown, not fresh green; a coarse sack cloth."""
    P['culm'] = cm.culm('Rack_Culm_R2', green=(.085, .088, .045), straw=(.26, .22, .12), mud_h=.12)
    P['split'] = mm.bamboo('Split_Bamboo_Hoop_R2', green=(.08, .08, .05), straw=(.24, .2, .12))
    P['hoop'] = P['split']
    photo_wood(P['culm'], 'Wood059', along=1.2, across=.12, contrast=.8, sat=0., rough=.35, bump=.3, bump_dist=.0015, end=.1)
    photo_wood(P['split'], 'Wood059', along=1.0, across=.1, contrast=.7, sat=0., rough=.3, bump=.25, bump_dist=.0012, end=.1)
    bamboo_skin(P["culm"])
    # Smaller weathered reeds under the coarser structural splints.
    P['weave_basket'] = mm.weave('Basket_Weave_Aged',(.30,.216,.113),(.133,.079,.034),
        reed=.011,block=.02618,plain=True,green_cast=.08,wobble=.0045,strip_var=.30)
    g = tm.G(P['culm']); ci, col = _out_color(g)
    B = g.attr('bam'); bs = g.node('ShaderNodeSeparateXYZ'); g.link(B, bs.inputs[0])
    tone = g.ramp(bs.outputs['Z'], [(0., (.74, .76, .78)), (.5, (1., 1., 1.)), (1., (1.2, 1.12, .98))])     # every pole its own shade
    col = g.mul(1., col, tone)
    col = g.mix(g.math('MULTIPLY', g.maprange(bs.outputs['X'], .02, .004), .6), col, (.035, .028, .016))     # darker node bands
    P_, Z, up = cm._p(g)
    grip = g.math('MULTIPLY', g.math('MULTIPLY', g.maprange(Z, .85, 1.0), g.maprange(Z, 1.45, 1.3)), g.maprange(g.noise(P_, 9., 3, .5), .35, .6))
    col = g.mix(g.math('MULTIPLY', grip, .55), col, g.mul(1., col, (1.35, 1.25, 1.05)))      # hand-polished
    g.link(col, ci)
    ri = g.n['OUT_ROUGH'].inputs[0]; g.link(g.math('SUBTRACT', ri.links[0].from_socket, g.math('MULTIPLY', grip, .25)), ri)
    for k in ('weave_tray', 'weave_basket'):
        g = tm.G(P[k]); ci, col = _out_color(g)
        P_, Z, up = cm._p(g)
        col = g.mul(1., col, (.72, .68, .6))          # r3: years in the sun and smoke: greyer and darker than new split bamboo
        col = g.mix(g.math('MULTIPLY', g.maprange(g.noise(P_, 4., 4, .55), .45, .7), .45), col, g.mul(1., col, (.62, .58, .5)))   # handled, stained patches
        if k == 'weave_basket':
            # Uneven sun-fading across the outer fibres, dried residue caught in the weave.
            pat = g.noise(P_, 14., 4, .67)
            col = g.mul(1.,col,g.ramp(pat,[(.30,(.54,.48,.39)),(.67,(1.35,1.19,1.03))]))
            col = g.mul(1.,col,g.ramp(g.noise(P_,148.,2,.58),[(.28,(.65,.56,.51)),(.65,(1.1,1.08,1.03))]))
        nz = g.node('ShaderNodeSeparateXYZ'); g.link(g.geo('Normal'), nz.inputs[0])
        under = g.maprange(nz.outputs['Z'], -.1, -.6)                     # the bottoms: they sat on damp ground
        col = g.mix(g.math('MULTIPLY', under, .7), col, g.mul(1., col, (.45, .42, .38)))
        col = g.mul(1., col, g.ramp(g.ao(.05), [(0, (.45, .42, .4)), (1, (1, 1, 1))]))
        # r3b (player-height look: too clean on the ground): soil splashed up the lowest 10-15 cm of whatever stands on the ground
        # (baskets on the earth; the trays up on the shelf sit above 0.5 m and get none), ragged top edge
        soil = g.maprange(g.math('ADD', Z, g.math('MULTIPLY', g.noise(P_, 7., 4, .55), .09)), .16, .04)
        col = g.mix(g.math('MULTIPLY', soil, .75), col, g.mul(1., col, (.42, .36, .28)))
        g.link(col, ci)
    P['twine'] = mm.hemp('Hemp_Twine_R2', (.15, .105, .05), twist=220.0)
    g = tm.G(P['twine']); ci, col = _out_color(g)
    col = g.mix(g.math('MULTIPLY', g.maprange(g.noise(g.geo('Position'), 30., 3, .5), .4, .65), .6), col, (.06, .045, .025))   # grimy
    g.link(col, ci)
    P['leaf'] = cm.weed_leaf('Dried_Herb_Leaf_R2', (.05, .055, .022), (.11, .115, .045), (.16, .15, .065))        # dried olive
    P['leaf2'] = cm.weed_leaf('Dried_Herb_Leaf_Pale_R2', (.09, .085, .035), (.19, .17, .075), (.27, .23, .11))   # dried yellow-brown
    P['leaf_dry'] = cm.weed_leaf('Dried_Herb_Leaf_Brown_R2', (.08, .055, .025), (.16, .11, .05), (.23, .16, .075))
    import photo_tex as pt
    leaf, _ = pt._image('Leaf001', 'Color')
    for key, tint in [('leaf',(.095,.128,.026)),('leaf2',(.30,.205,.049)),('leaf_dry',(.225,.096,.025))]:
        g = tm.G(P[key])
        ci, base = _out_color(g)
        uv = g.attr('leaf_uv')
        channel = pt._sep(g, pt._tex(g,leaf,uv))[1]
        veins = g.maprange(channel, .045, .40)
        mid = g.maprange(g.math('ABSOLUTE',g.math('SUBTRACT',pt._sep(g,uv)[0],.246)),.029,.005)
        leaf_col = g.mul(1.,tint,g.ramp(veins,[(0.,(.38,.36,.28)),(1.,(1.67,1.54,1.19))]))
        g.link(g.mix(g.math('MULTIPLY',mid,.60),g.mix(.78,base,leaf_col),(.44,.31,.109)),ci)
    P['chilli_red'] = tm.plain('Dried_Pepper_Rust',(.29,.024,.007),rough=.52,noise=.42,scale=85.)
    P['flower_tip'] = tm.plain('Flower_Ochre',(.82,.46,.042),rough=.72,noise=.38,scale=95.)
    P['lavender_tip'] = tm.plain('Dried_Violet',(.33,.20,.42),rough=.82,noise=.36,scale=95.)
    P['stem'] = tm.plain('Herb_Stem_R2', (.13, .1, .045), rough=.8, noise=.3)
    P['sack'] = mm.weave('Sack_Burlap', (.36, .29, .17), (.15, .11, .065), reed=.0045, block=.009, plain=True, green_cast=0., wobble=.002, strip_var=.25)
    g = tm.G(P['sack']); ci, col = _out_color(g)
    P_, Z, up = cm._p(g)
    col = g.mix(g.math('MULTIPLY', g.maprange(g.math('ADD', Z, g.math('MULTIPLY', g.noise(P_, 8., 3, .5), .12)), .26, .04), .85), col, (.05, .036, .022))   # dirt from the ground (r3b: higher and stronger, it did not show)
    col = g.mix(g.math('MULTIPLY', g.maprange(g.noise(P_, 2.5, 4, .55), .5, .72), .4), col, g.mul(1., col, (.6, .54, .45)))   # handled, sat in, stained
    col = g.mul(1., col, g.ramp(g.ao(.04), [(0, (.4, .37, .34)), (1, (1, 1, 1))]))
    g.link(col, ci)


def burlap(name):
    """Coarse sack cloth (procedural: no burlap scan in the shared set yet): a plain weave of fat yarns on world position, yarn slubs,
    dust in the weave, darker and dirtier toward the bottom where it stands on the ground."""
    m, g = tm._new(name, 'Main')
    P_, Z, up = cm._p(g)
    wx = g.wave(g.vmath('ADD', P_, (0., 0., 0.)), 260., 2., 'BANDS', 'Z', 2)
    sx = g.node('ShaderNodeSeparateXYZ'); g.link(P_, sx.inputs[0])
    ang = g.math('ARCTAN2', sx.outputs['Y'], sx.outputs['X'])
    cw = g.node('ShaderNodeCombineXYZ'); g.link(g.math('MULTIPLY', ang, .16), cw.inputs[0]); g.link(Z, cw.inputs[1])
    wy = g.wave(cw.outputs[0], 260., 2., 'BANDS', 'X', 2)
    weave = g.math('MULTIPLY', wx, wy)
    slub = g.noise(g.vmath('MULTIPLY', P_, (60., 60., 8.)), 1., 3, .5)
    col = g.ramp(g.math('ADD', g.math('MULTIPLY', weave, .55), g.math('MULTIPLY', slub, .45)), [(.15, (.10, .075, .042)), (.5, (.22, .17, .10)), (.85, (.31, .25, .15))])
    col = g.mul(1., col, g.ramp(g.noise(P_, 3., 3, .5), [(.3, (.8, .78, .74)), (.7, (1.08, 1.05, 1.0))]))
    dirt = g.maprange(g.math('ADD', Z, g.math('MULTIPLY', g.noise(P_, 8., 3, .5), .12)), .22, .04)
    col = g.mix(g.math('MULTIPLY', dirt, .7), col, (.07, .05, .03))
    col = g.mul(1., col, g.ramp(g.ao(.04), [(0, (.4, .37, .34)), (1, (1, 1, 1))]))
    tm._finish(g, col, g.math('ADD', .86, g.math('MULTIPLY', weave, .08)), 0., g.bump(g.math('ADD', weave, g.math('MULTIPLY', slub, .4)), .5, .002), spec=.25)
    return m


def sack(P, R, name, p, h=.5, r=.2, fold=.06):
    """A sack of grain, open and rolled down (r3, #165 'still reads like an urn'): a soft body, widest low where the weight sits, a little
    square in plan (a folded cloth tube has corners), slack vertical folds under the mouth and creases round the bottom, leaning; the mouth
    rolled down into a lumpy, uneven roll; the grain heaped up above the roll, and some spilled at the foot."""
    from ti_core import mesh as _mesh
    from mathutils import noise as _nz, Vector as _V
    x0, y0, z0 = p; ns, nr = 36, 18; Vv, F = [], []
    sd = R.uniform(0, 9)
    lean = R.uniform(-.035, .035), R.uniform(-.03, .03)
    def prof(t):            # radius factor along the height: sits wide, a soft belly low down, narrower to the mouth
        return (.94 + .16 * math.sin(math.pi * min(1., t * 1.25 + .04)) ** .7 - .12 * t) * (.86 + 1.4 * t if t < .1 else 1.)
    for j in range(nr + 1):
        t = j / nr; z = z0 + h * t
        for i in range(ns):
            a = math.tau * i / ns
            sq = 1 + .07 * math.cos(4 * a + sd)                                                # cloth-tube corners
            folds = .055 * max(0., math.sin(a * 6 + sd * 1.3 + 1.5 * t)) ** 2 * max(0., (t - .45) / .55)   # slack folds under the mouth
            folds -= .035 * max(0., math.sin(a * 11 + sd * 2.1)) ** 3 * max(0., (t - .55) / .45)
            crease = -.03 * max(0., math.sin(t * 26 + a * 2 + sd)) ** 4 * max(0., 1 - t / .4)          # creases where it slumped
            wob = .045 * _nz.noise(_V((math.cos(a) * 1.3 + sd, math.sin(a) * 1.3, t * 2.2)))
            rr = r * prof(t) * sq * (1 + folds + crease + wob)
            Vv.append((x0 + rr * math.cos(a) * 1.06 + lean[0] * t * h * 2, y0 + rr * math.sin(a) * .94 + lean[1] * t * h * 2,
                       z + .015 * math.sin(a * 2 + sd) * t))
    for j in range(nr):
        for i in range(ns):
            a0, a1 = j * ns + i, j * ns + (i + 1) % ns
            F.append((a0, a1, a1 + ns, a0 + ns))
    c0 = len(Vv); Vv.append((x0, y0, z0 + .004))
    for i in range(ns):
        F.append((c0, (i + 1) % ns, i))
    o = _mesh(name, Vv, F, P['sack'], smooth=True, detail=1, group='Wood', grain='z')
    from cr_parts import set_attr_list as _sal
    cx_ = sum(v.co.x for v in o.data.vertices) / len(o.data.vertices); cy_ = sum(v.co.y for v in o.data.vertices) / len(o.data.vertices)
    _sal(o, 'wuv', [((math.atan2(v.co.y - cy_, v.co.x - cx_) * r * 1.6, v.co.z * 1.6, 0.)) for v in o.data.vertices])   # weave along and around
    # the rolled-down mouth: a ring of cloth, thick and lumpy, sitting a little low on one side
    top = nr * ns
    ring = [_V(Vv[top + i]) for i in range(ns)]
    cxm = sum(v.x for v in ring) / ns; cym = sum(v.y for v in ring) / ns
    mv, mf, mw = [], [], []
    nm = 10
    for i in range(ns):
        a = math.tau * i / ns
        c = ring[i]; d = _V((c.x - cxm, c.y - cym, 0.)); d.normalize()
        th = fold * (.36 + .2 * _nz.noise(_V((math.cos(a) * 2 + sd, math.sin(a) * 2, 3.))) + .12 * _nz.noise(_V((math.cos(a) * 6 + sd, math.sin(a) * 6, 5.))))
        sag = .02 * _nz.noise(_V((math.cos(a) + sd, math.sin(a), 7.))) + .008 * math.sin(a * 5 + sd)   # roll thickness and height vary
        for k in range(nm):
            b = math.tau * k / nm
            off = d * (th * .55 + th * .5 * math.cos(b)) + _V((0, 0, -th * .45 + th * .5 * math.sin(b) + sag))
            mv.append(tuple(c + off)); mw.append((a * r * 1.6, (c.z + th * b / math.tau) * 1.6, 0.))
    for i in range(ns):
        for k in range(nm):
            q = lambda ii, kk: (ii % ns) * nm + kk % nm
            mf.append((q(i, k), q(i + 1, k), q(i + 1, k + 1), q(i, k + 1)))
    lip = _mesh(name + '_Lip', mv, mf, P['sack'], smooth=True, detail=1, group='Wood', grain='z')
    _sal(lip, 'wuv', mw)
    # the grain heaped up above the roll (a low cone with a soft top), then grains on it and a few spilled at the foot
    hv, hf = [], []
    rings = ((1.0, 0.), (.78, .45), (.5, .78), (.22, .95))
    rt = sum((v - _V((cxm, cym, v.z))).length for v in ring) / ns
    hz = ring[0].z
    peak = rt * (.38 + .1 * R.random())
    for (fr, fz) in rings:
        for i in range(ns):
            a = math.tau * i / ns
            rr = rt * .97 * fr * (1 + .04 * _nz.noise(_V((math.cos(a) * 3 + sd, math.sin(a) * 3, fz * 4))))
            hv.append((cxm + rr * math.cos(a), cym + rr * math.sin(a), hz - .012 + peak * fz + .006 * _nz.noise(_V((math.cos(a) * 5, math.sin(a) * 5, sd)))))
    for j in range(len(rings) - 1):
        for i in range(ns):
            a0, a1 = j * ns + i, j * ns + (i + 1) % ns
            hf.append((a0, a1, a1 + ns, a0 + ns))
    ap = len(hv); hv.append((cxm, cym, hz - .012 + peak))
    for i in range(ns):
        hf.append(((len(rings) - 1) * ns + i, (len(rings) - 1) * ns + (i + 1) % ns, ap))
    _mesh(name + '_Grain', hv, hf, P['millet'], smooth=True, detail=1, group='Wood')
    def heap_fz(fr):       # the heap's height fraction at radius fraction fr (piecewise along the rings)
        pts = [(0., 1.)] + [(f, z) for f, z in reversed(rings)]
        for (f0, z0_), (f1, z1_) in zip(pts, pts[1:]):
            if f0 <= fr <= f1:
                return z0_ + (z1_ - z0_) * (fr - f0) / (f1 - f0)
        return 0.
    for k in range(70):
        a = R.uniform(0, math.tau); q = .92 * math.sqrt(R.random())
        sphere('Sack_Grain', (cxm + rt * .97 * q * math.cos(a), cym + rt * .97 * q * math.sin(a), hz - .012 + peak * heap_fz(q) + .002),
               .0055, P['millet'], scale=(1, 1, .85), seg=6, ring=4, detail=2, group='Wood')
    for k in range(14):     # spilled at the foot
        a = R.uniform(0, math.tau); q = r * R.uniform(1.0, 1.35)
        sphere('Sack_Grain', (x0 + q * math.cos(a), y0 + q * math.sin(a), z0 + .004), .0055, P['millet'], scale=(1, 1, .7), seg=6, ring=4, detail=2, group='Wood')


def tied_basket(P, name, pos, s, style):
    """Split bamboo braces pressed against the curved wall, bound under the lip."""
    vc.bamboo_basket(P, name, pos, s=s)
    x,y,z = pos
    def at(a,r,h):
        return (x+s*r*math.cos(a), y+s*r*math.sin(a), z+s*h)
    # Crossed laths tuck behind the foot and rim. Alternate radial height at crossings.
    if style in ('diamond','rib'):
        n = 12 if style == 'diamond' else 9
        for handed in ((1,-1) if style=='diamond' else (1,)):
            for i in range(n):
                vv,ff=[],[]
                for j,(h,r) in enumerate(((.018,.161),(.026,.171),(.054,.185),(.080,.196),(.115,.203),(.150,.210),(.18,.208),(.207,.205),(.218,.205))):
                    angle = math.tau*i/n + .14 + (handed*.57 if style=='diamond' else .03)*(h-.018)/.2
                    lift = .0029 + handed*.0025*math.cos(math.tau*(h-.018)/.18) if style=='diamond' else .0015
                    width = (.036+.004*math.sin(i*7+j*.6)) if style=='diamond' else .044
                    vv.extend([at(angle+k*width,r+lift,h) for k in (-1,1)])
                    if j: ff.append((2*j-2,2*j-1,2*j+1,2*j))
                mesh(name+'_Splint',vv,ff,P['split'],solid=.003*s,smooth=True,detail=1,group='Wood',grain='z')
    if style in ('handle','low'):
        height = .228 if style=='handle' else .098
        for k in (-1,1):
            pts=[]
            for i in range(19):
                a=math.pi*i/18
                u=.203*math.cos(a)
                pts.append((x+s*u,y+s*(k*.005+.036*math.sin(a)),z+s*(.202+height*math.sin(a))))
            tube(name+'_Hoop',pts,s*.0057,P['split'],res=6,detail=1,group='Wood')
        for side in (-1,1):
            for j in range(3):
                pts=[(x+s*side*(.203+.009*math.cos(k*math.pi/4)),y+s*(.004+.014*math.sin(k*math.pi/4)),z+s*(.218+.005*j)) for k in range(9)]
                tube(name+'_Wrap',pts,.0027*s,P['twine'],res=5,detail=1,group='Wood')


def r2_ground(P, R):
    """r2: what stands round the rack on the ground (concept 3): two big baskets, sacks on the low shelf's ends and at the right."""
    tied_basket(P, 'Ground_Basket', (-1.62, -.12, 0.), 1.85, 'handle')
    tied_basket(P, 'Ground_Basket', (.78, -.98, 0.), 1.6, 'diamond')
    sack(P, R, 'Grain_Sack', (1.62, -.05, 0.), h=.5, r=.25, fold=.11)
    sack(P, R, 'Grain_Sack', (-.02, .04, V.get('top_Low', Z_LOW) + .002), h=.4, r=.17, fold=.09)


# ------------------------------------------------------------------ frame
def _xl(*a, **k): return xlash(*a, seg=4, step=.02, **k)       # coarser cord than the kit default: a rack has about twenty joints
def _l(*a, **k): return lash(*a, seg=4, step=.02, **k)


def frame(P, R):
    up = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * PX, sy * PY
            top = H - .02 + R.uniform(-.02, .02) if sy < 0 else H - .1
            pole(f'Upright_{"LR"[sx > 0]}{"FB"[sy > 0]}', (x, y, 0.), (x + R.uniform(-.01, .01), y + R.uniform(-.01, .01), top), RU, RU * .88,
                 P['culm'], node_gap=.38, seed=R.randrange(99), seg=12, group='Wood')
            up[(sx, sy)] = top
    # hanging pole on the front, past the uprights; side and back top poles a little lower
    zf = Z_HANG; rh = SZ['hang']
    pole('Hang_Pole', (-XL / 2, -PY - RU - rh + .006, zf), (XL / 2, -PY - RU - rh + .006, zf + .01), rh, rh * .9, P['culm'], node_gap=.4, seed=3,
         seg=12, group='Wood')
    for sx in (-1, 1):
        _xl(f'Lash_Hang_{sx}', (sx * PX, -PY - RU * .5 - rh * .5, zf), (0, 0, 1), RU, (1, 0, 0), rh, .004, P['twine'])
        zs = H - .16
        tr = SZ['top']
        pole(f'Top_Side_{sx}', (sx * (PX + RU + tr - .002), -PY - .1, zs), (sx * (PX + RU + tr - .002), PY + .1, zs + .01), tr, tr * .92, P['culm'],
             node_gap=.4, seed=7 + sx, seg=10, group='Wood')
        for sy in (-1, 1):
            _xl(f'Lash_TopSide_{sx}{sy}', (sx * (PX + RU * .5 + tr * .5 - .001), sy * PY, zs), (0, 0, 1), RU, (0, 1, 0), tr, .0038, P['twine'])
    tr = SZ['top']
    pole('Top_Back', (-XL / 2 + .08, PY + RU + tr - .002, H - .22), (XL / 2 - .08, PY + RU + tr - .002, H - .21), tr, tr * .92, P['culm'], node_gap=.4, seed=11,
         seg=10, group='Wood')
    # shelves: side bearers, front/back rails, slats
    for zt, nm in ((Z_SHELF, 'Shelf'), (Z_LOW, 'Low')):
        br, rl, sl = SZ['bear'], SZ['rail'], SZ['slat']
        zb = zt - sl * 2 - br - .002                       # bearer axis: the slats lie on the rails, the rails on the bearers
        for sx in (-1, 1):
            pole(f'{nm}_Bearer_{sx}', (sx * (PX - RU - br), -PY - .08, zb), (sx * (PX - RU - br), PY + .08, zb + .006), br, br * .95, P['culm'],
                 node_gap=.4, seed=R.randrange(99), seg=10, group='Wood')
            for sy in (-1, 1):
                _xl(f'Lash_{nm}_{sx}{sy}', (sx * (PX - RU * .5 - br * .5), sy * PY, zb), (0, 0, 1), RU, (0, 1, 0), br, .0035, P['twine'])
        zr = zb + br + rl - .002
        for sy in (-1, 1):
            pole(f'{nm}_Rail_{sy}', (-PX - .1, sy * (PY - RU - rl), zr), (PX + .1, sy * (PY - RU - rl), zr + .004), rl, rl * .95, P['culm'],
                 node_gap=.42, seed=R.randrange(99), seg=10, group='Wood')
        n = SZ['slats'][0 if nm == 'Shelf' else 1]
        zs_ = zr + rl + sl - .002
        for i in range(n):
            y = -PY + .06 + i * (2 * PY - .12) / (n - 1)
            pole(f'{nm}_Slat', (-PX + RU + .01, y + R.uniform(-.006, .006), zs_), (PX - RU - .01, y + R.uniform(-.006, .006), zs_ + .001),
                 sl, sl, P['culm'], node_gap=.45, seed=R.randrange(999), seg=6 if V.get('r2') else 5, group='Wood')
        V[f'top_{nm}'] = zs_ + sl                          # what sits on this shelf stands here
    # crossed braces at the back
    yb = PY + RU + SZ['brace']
    for a, b in (((-PX, yb, .25), (PX, yb, H - .32)), ((PX, yb, .25), (-PX, yb, H - .32))):
        pole('Back_Brace', a, b, SZ['brace'], SZ['brace'] * .95, P['culm'], node_gap=.42, seed=R.randrange(99), seg=10, group='Wood')
    d = Vector((2 * PX, 0, H - .57)).normalized()
    _xl('Lash_Brace_X', (0., yb, (.25 + H - .32) / 2), tuple(d), SZ['brace'], (-d.x, 0, d.z), SZ['brace'], .0035, P['twine'])
    for sx in (-1, 1):
        _l(f'Lash_Brace_{sx}', (sx * (PX - .03), yb - .005, .27), (0, 0, 1), RU, .05, .0035, P['twine'], turns=4)
        _l(f'Lash_Brace_Top_{sx}', (sx * (PX - .03), yb - .005, H - .34), (0, 0, 1), RU, .05, .0035, P['twine'], turns=4)


# ------------------------------------------------------------------ hanging goods
def _cord(x, z0, z1, P, R):
    tube('Hang_Cord', [(x, -PY - RU - .032 + .006, z0), (x + R.uniform(-.005, .005), -PY - RU - .026, z1)], .0035, P['twine'], res=4, detail=1, group='Wood')


def sprig(name, path, radii, mat, seg=6, weight=1.):
    # A small tapered stalk or fluted flower spike, closed at both ends.
    axis = (path[-1]-path[0]).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    verts, faces = [], []
    for k, (point, radius) in enumerate(zip(path,radii)):
        for j in range(seg):
            a = math.tau*j/seg + .21*k
            verts.append(tuple(point + radius*(math.cos(a)*u + math.sin(a)*v)))
            if k:
                b = (k-1)*seg
                n = (j+1)%seg
                faces.append((b+j,b+n,b+n+seg,b+j+seg))
    faces.extend([tuple(reversed(range(seg))),tuple(range(len(verts)-seg,len(verts)))])
    return mesh(name,verts,faces,mat,grain='z',group='Wood',detail=1,smooth=True,uvw=weight)


def dried_chillies(P,R,x):
    y = -PY - RU - .026
    top = Z_HANG-.03
    end = top - (.53 if x<.5 else .44)
    tube('Chilli_Cord',[(x,y,top),(x,y,end)],.004,P['twine'],res=4,group='Wood',detail=1)
    for j in range(27):
        a = j*2.4+R.uniform(-.83,.83)
        z = top-.072-(top-.072-end)*j/26
        axis = Vector((math.cos(a),math.sin(a),0))
        side = Vector((-axis.y,axis.x,0))
        p0 = Vector((x,y,z))
        p1 = p0 + .022*axis + Vector((0,0,-.016))
        sprig('Calyx',[p0,p1,p1+Vector((0,0,-.009))],[.002,.009,.012],P['chilli_stem'])
        drop = Vector((0,0,-R.uniform(.075,.119)))
        path = [p1+drop*t+axis*.027*math.sin(2.55*t)+side*.014*t*t for t in (0.,.14,.38,.65,.86,1.)]
        sprig('Chilli',path,[.008,.014,.012,.008,.004,.001],P['chilli'] if j%3 else P['chilli_red'],7,2.)
    V['low'] = min(V.get('low',9.),end-.12)


def dry_leaf(mat, root, axis, length, turn):
    # A folded midrib, curled edge and a tip rolled to one side.
    w = Vector((math.cos(turn), math.sin(turn), 0))
    w = (w-axis*w.dot(axis)).normalized()
    front = axis.cross(w)
    verts, coords, faces = [], [], []
    for k, (t, width) in enumerate(((0,.05),(.24,.84),(.52,1),(.80,.58),(1,.04))):
        c = root + length*(axis*t + front*(.14*math.sin(3*t)-.16*t*t) + w*.12*t*t)
        for q in (-1,0,1):
            edge = abs(q)*width*(.07+.045*q*math.sin(5*t+turn))
            verts.append(tuple(c+length*(q*width*.215*w+front*edge)))
            coords.append((.246+.147*q*width,.13+.695*t,0.))
        if k:
            for j in (0,1):
                a = (k-1)*3+j
                faces.append((a,a+1,a+4,a+3))
    o = mesh('Herb_Leaf',verts,faces,mat,solid=.0014,grain='z',detail=1,group='Wood',uvw=.55)
    set_attr_list(o,'leaf_uv',coords)
    cell = 3 if 'Brown' in mat.name else 2 if 'Pale' in mat.name else 1
    set_attr_list(o,'herb_cell',[(q,t,cell) for t in (0.,.24,.52,.80,1.) for q in (-1.,0.,1.)])


def lavender(P, tip, d, angle, seed):
    # Four staggered whorls, with a short apical bud over the last one.
    u = d.orthogonal().normalized()
    v = d.cross(u)
    sprig('Flower_Core',[tip,tip+d*.101],[.0022,.0012],P['stem'],5)
    verts,faces,uv = [],[],[]
    for j in range(13):
        tier = j//3
        phi = angle + j*2.39996
        side = u*math.cos(phi)+v*math.sin(phi)
        w = d.cross(side)
        axis = (d+side*(.85-.12*tier)).normalized()
        depth = w.cross(axis)
        center = tip+d*(tier*.023+.002*math.sin(seed+j))
        size = .00635*(1-.067*tier+.13*math.cos(3*j+angle))
        length = .032-.001*tier+.002*math.sin(j+seed)
        cell = 4+(j+seed)%5
        b = len(verts)
        verts.append(tuple(center))
        uv.append((0.,0.,cell))
        for k,(t,r) in enumerate(((.46,.88),(.82,.92))):
            for i in range(6):
                a = i*math.pi/3
                verts.append(tuple(center+axis*length*t+size*r*(math.cos(a)*w+math.sin(a)*depth)))
                uv.append((math.cos(a+.16),t,cell))
        verts.append(tuple(center+axis*length))
        uv.append((0.,1.,cell))
        for i in range(6):
            l,m=b+1+i,b+1+(i+1)%6
            faces.extend([(b,m,l),(l,m,m+6,l+6),(l+6,m+6,b+13)])
    o = mesh('Flower_Buds',verts,faces,P['lavender_tip' if seed%3 else 'lavender'],
             grain='z',group='Wood',detail=1,smooth=True,uvw=.45)
    set_attr_list(o,'herb_cell',uv)


def herb_bundle(P, R, x, kind):
    """A tied bunch hung upside down: stems up to the tie, sprigs fanning down with leaves (H), yellow flower heads (Y) or lavender
    spikes (L) at the bottom."""
    top = Z_HANG - .035; L0 = R.uniform(.07, .1); kz = top - L0
    if V.get('r2'):
        kz = top - (.135 if V['bundle'] % 2 else .058) - R.uniform(0,.022)
        y = -PY - RU - .026
        for j in range(3):
            tube('Binding',[(x+.026*math.cos(a*.524), y+.026*math.sin(a*.524), kz-.014+j*.011+.003*math.cos(a*.524)) for a in range(13)],.005,P['twine'],res=5,detail=1,group='Wood')
    _cord(x, top, kz, P, R)
    lathe('Herb_Tie', [(0., -.01), (.018, -.01), (.022, 0.), (.022, .022), (.018, .03), (0., .03)], (x, -PY - RU - .026, kz - .015), P['twine'], seg=10,
          detail=1, group='Wood')
    K = Vector((x, -PY - RU - .026, kz - .02))
    n = R.randint(*SZ['stems']) if kind != 'L' else R.randint(24, 28) + (8 if V.get('r2') else 0)
    Ls = R.uniform(*SZ['Ls']) if kind != 'L' else R.uniform(.36, .44) + (.06 if V.get('r2') else 0.)
    if V.get('r2'):
        n = {'H':23,'Y':21,'L':29}[kind]
        Ls = {'H':.521,'Y':.510,'L':.453}[kind] + R.uniform(-.018,.018)
    for s in range(n):
        a = R.uniform(0, math.tau); spread = R.uniform(.05, .3)
        if V.get('r2'):
            a = s*2.39996 + V['bundle']
            spread = R.uniform(.09, .248)
        d = Vector((math.sin(spread) * math.cos(a), math.sin(spread) * math.sin(a) * .7, -math.cos(spread))).normalized()
        L = Ls * R.uniform(.84 if V.get("r2") else .75, 1.)
        tip = K + d * L
        if V.get('r2'):
            offset = Vector((math.cos(a)*.014,math.sin(a)*.014,0))
            K0 = K+offset
            sprig('Herb_Stem',[K0+Vector((0,0,.043+.012*math.sin(s))),K0,tip],[.0026,.002,.0016],P['stem'],5)
            if kind=='L':
                # Elongated purple racemes, two narrow leaves halfway down each stem.
                for k in range(2):
                    root = K0.lerp(tip,.39+.24*k+.07*math.sin(a))
                    dry_leaf(P['leaf'],root,(d+Vector((.29*math.cos(a+k*3),.3*math.sin(a),0))).normalized(),.078,a+k)
                lavender(P,tip,d,a,s)
                continue
        else:
            tube('Herb_Stem', [tuple(K + Vector((0, 0, .04))), tuple(K), tuple(tip)], .0025, P['stem'], res=4, detail=1, group='Wood')
        if kind == 'L':
            q = tip + d * .035
            sphere('Lavender_Spike', tuple(q), .011, P['lavender'], scale=(1, 1, 3.6), seg=8, ring=6, detail=1, group='Wood').rotation_euler = \
                d.to_track_quat('Z', 'Y').to_euler()
            continue
        nl = R.randint(4, 5) if V.get('r2') else R.randint(5, 6)
        for k in range(nl):
            t = .22 + .78 * k / (nl - 1)
            if V.get('r2'):
                t = .17 + (.63 if kind=='Y' else .74)*(k+.30*math.sin(s*4.7+k))/(nl-1)
                b = K0.lerp(tip,t)
            else:
                b = K + d * (L * t)
            side = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized()
            out = (side * R.choice((-1, 1)) * math.cos(k * 2.1) + d.cross(side) * math.sin(k * 2.1)).normalized()
            ll = R.uniform(.075,.105) if V.get("r2") else R.uniform(.07, .1)
            leaf_dir = (out * .55 + d * .8).normalized()
            from ti_core import leaf_petal
            lm = (P['leaf'] if (s + k) % 3 else P['leaf2']) if not V.get('r2') else \
                (P['leaf_dry'] if kind == 'Y' or (s + k + V['bundle']) % 4 == 0 else P['leaf'] if (s + V['bundle']) % 3 else P['leaf2'])
            if V.get('r2'):
                if kind=='H' and V['bundle']%2==0:
                    lm=P['leaf'] if (s+k)%5 else P['leaf2']
                dry_leaf(lm,b,leaf_dir,ll, a+k*2.4)
                continue
            leaf_petal('Herb_Leaf', tuple(b), tuple(b + leaf_dir * ll), ll * .17, lm, lift=.25, detail=1, group='Wood', grain='z')
        if kind == 'Y' and V.get('r2'):
            for j in range(5):
                a0 = a+math.tau*j/5
                p = Vector((math.cos(a0),math.sin(a0),-.65))
                sprig('Flower_Head',[tip,tip+p*.018,tip+p*.025],[.003,.011,.005],
                      P['flower_tip' if j%2 else 'yellow'],5,2.)
        elif kind == 'Y':
            for j in range(4):
                c = tip + Vector((R.uniform(-.012, .012), R.uniform(-.012, .012), R.uniform(-.01, .01)))
                sphere('Yellow_Flower', tuple(c), R.uniform(.009, .013), P['yellow'], scale=(1, 1, .7), seg=6, ring=4, detail=1, group='Wood')
    V['low'] = min(V.get('low', 9.), K.z - Ls - (.12 if V.get('r2') else .05))


def chilli_string(P, R, x):
    top = Z_HANG - .035; L = R.uniform(.5, .62)
    _cord(x, top, top - .05, P, R)
    z = top - .06; k = 0
    while z > top - L:
        for j in range(3):
            a = k * 2.4 + j * 2.1
            d = Vector((math.cos(a) * .55, math.sin(a) * .4, -.75)).normalized()
            p0 = Vector((x + math.cos(a) * .012, -PY - RU - .026 + math.sin(a) * .01, z))
            ln = R.uniform(.07, .1); side = d.cross(Vector((0, 0, 1))).normalized()
            pts = [p0, p0 + d * ln * .5 + side * R.uniform(-.008, .008), p0 + d * ln]
            tube('Chilli', [tuple(q) for q in pts], .0095, P['chilli'], radii=[1., .85, .22], res=6, detail=1, group='Wood')
            tube('Chilli_Stem', [tuple(p0 + d * .004), tuple(p0 - d * .014)], .003, P['chilli_stem'], res=4, detail=2, group='Wood')
        z -= .045; k += 1
    tube('Chilli_Cord', [(x, -PY - RU - .026, top - .05), (x, -PY - RU - .026, z + .02)], .003, P['twine'], res=4, detail=1, group='Wood')
    V['low'] = min(V.get('low', 9.), z - .1)


def corn_bunch(P, R, x):
    """Three dried cobs, husks pulled back and tied (the vl_lived corn string, one bundle)."""
    import vl_lived as vl
    top = Z_HANG - .035; K = Vector((x, -PY - RU - .03, top - .14))
    _cord(x, top, K.z + .02, P, R)
    Vv, F = [], []; a0 = R.uniform(0, math.tau)
    for j in range(3):
        a = a0 + j * math.tau / 3; th = R.uniform(.28, .36)
        d = Vector((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a) * .6, -math.cos(th)))
        T_ = K + d * .09; vl._cob(Vv, F, T_, d, R.uniform(.19, .23), R.uniform(.027, .031))
        out = Vector((math.cos(a), math.sin(a), 0.)); out = (out - d * out.dot(d)).normalized(); tan = d.cross(out).normalized()
        for q in range(3):
            o2 = (out * math.cos(q * 2.1) + tan * math.sin(q * 2.1)).normalized(); t2 = d.cross(o2).normalized()
            B = T_ + o2 * .018
            def fn(s, t, B=B, o2=o2, t2=t2):
                p = B.lerp(K + o2 * .012, t) + o2 * (.016 * math.sin(math.pi * t))
                w = .04 * (1 - t) + .008 * t
                return tuple(p + t2 * (s - .5) * w)
            sheet('Corn_Husk', 2, 5, fn, P['husk'], solid=.0012, detail=1, group='Wood')
    o = mesh('Dried_Corn', Vv, F, P['corn'], smooth=True, grain='z', detail=1, group='Wood')
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    lathe('Corn_Tie', [(0., -.008), (.016, -.008), (.019, 0.), (.019, .014), (.016, .022), (0., .022)], tuple(K), P['twine'], seg=10, detail=1, group='Wood')
    V['low'] = min(V.get('low', 9.), K.z - .35)


def pole_loop(P, x):
    # Two helical turns, tied to the short vertical cord at the underside.
    f = (x+XL/2)/XL
    y = -PY-RU-SZ['hang']+.006
    z = Z_HANG+.01*f
    r = SZ['hang']*(1-.1*f)+.003
    points = [(x-.005+.010*i/32, y+r*math.sin(i*math.pi/8), z-r*math.cos(i*math.pi/8)) for i in range(33)]
    tube('Hanging_Loop',points,.0045,P['twine'],res=3,group='Wood',detail=1,uvw=1.65)
    sprig('Knot',[Vector((x,y,z-r+.004)),Vector((x,y+.007,Z_HANG-.046))],[.009,.006],P['twine'])


def hanging(P, R):
    kinds = VAR[V['var']]['hang']; n = len(kinds)
    for i, k in enumerate(kinds):
        V['bundle'] = i
        x = -1.06 + 2.12 * i / (n - 1) + R.uniform(-.02, .02)
        if V.get('r2'):
            x = -1.062 + (2.124/(n-1))*i + .006*math.sin(3.8*i)
            pole_loop(P,x)
        if k in 'HYL': herb_bundle(P, R, x, k)
        elif k == 'C': (dried_chillies if V.get('r2') else chilli_string)(P, R, x)
        elif k == 'N': corn_bunch(P, R, x)


# ------------------------------------------------------------------ shelf goods
def grain_pile(P, kind, z, radius, height):
    # Project every kernel onto the same triangulated surface used for the mound.
    from mathutils.bvhtree import BVHTree
    rng = random.Random('tray:'+kind)
    bean = kind=='bean'
    n, rows = 48, 14
    pts,faces = [(0.,0.,z+height+.005)], []
    for row in range(1,rows+1):
        t = row/rows
        for j in range(n):
            a = math.tau*j/n
            r = radius*.916*t*(1+.038*math.cos(3*a)+.026*math.sin(7*a+2*t))
            h = height*(1-t**1.35)**1.45*(1+.063*math.sin(5*a)*t)
            pts.append((r*math.cos(a),r*math.sin(a),z+.005+h+rng.uniform(-.003,.003)))
            l = 1+(row-1)*n+j
            u = 1+(row-1)*n+(j+1)%n
            if row==1: faces.append((0,l,u))
            else: faces.extend([(l-n,l,u),(l-n,u,u-n)])
    surface = BVHTree.FromPolygons(pts,faces,all_triangles=True)
    last=len(pts)-n
    pts.append((0.,0.,z-.002))
    for j in range(n):
        faces.append((len(pts)-1,last+(j+1)%n,last+j))
    body=tm.plain('Bed_'+kind,(.107,.016,.009) if bean else (.49,.255,.036),rough=.61,noise=.32)
    g=tm.G(body)
    ci,col=_out_color(g)
    cells=g.voronoi(g.geo('Position'),55. if bean else 102.)
    grain=g.ramp(cells,[(0.,(.14,.11,.075)),(.09,(.72,.60,.43)),(.24,(1.47,1.36,1.16))])
    g.link(g.mul(1.,col,grain),ci)
    bs=next(a for a in g.n if a.type=='BSDF_PRINCIPLED')
    g.link(g.bump(cells,.75,.004),bs.inputs['Normal'])
    mesh('Tray_'+kind+'_Heap',pts,faces,body,smooth=True,group='Wood',grain='z',uvw=11.)
    # Low-poly ellipsoids in three shades, batched to keep generation cheap.
    colors = ((.155,.021,.014),(.26,.050,.023),(.084,.012,.011)) if bean else (
        (.80,.50,.075),(.63,.34,.045),(.91,.71,.235))
    batches = [([],[]) for _ in colors]
    count = 675 if bean else 1220
    for k in range(count):
        a = k*2.39996323+rng.uniform(-.013,.013)
        r = radius*math.sqrt((k+.5)/count)*.976
        x,y = r*math.cos(a),r*math.sin(a)
        hit,normal,*_=surface.ray_cast(Vector((x,y,1.)),Vector((0,0,-1)))
        if hit is None:
            if rng.random()<.42: continue
            hit=Vector((x,y,.014+.005*r/radius))
            normal=Vector((0,0,1))
        rad=(.0103 if bean else .0061)*rng.uniform(.81,1.14)
        c=hit+normal*(rad*.36)
        verts,polys=batches[rng.randrange(3)]
        yaw=rng.uniform(0,math.tau)
        u=Vector((math.cos(yaw),math.sin(yaw),0.))
        v=normal.cross(u).normalized()
        u=v.cross(normal).normalized()
        seg=6 if bean else 5
        b=len(verts)
        verts.append(tuple(c-normal*rad*.77))
        for j in range(seg):
            theta=math.tau*j/seg
            verts.append(tuple(c+rad*((1.28 if bean else 1.)*math.cos(theta)*u+.93*math.sin(theta)*v)))
        verts.append(tuple(c+normal*rad*.82))
        for j in range(seg):
            l=b+1+j; m=b+1+(j+1)%seg
            polys.extend([(b,m,l),(b+1+seg,l,m)])
    for i,((verts,polys),tone) in enumerate(zip(batches,colors)):
        mat=tm.plain('Grain_'+kind+str(i),tone,rough=.32 if bean else .64,noise=.16)
        mesh('Loose_'+kind,verts,polys,mat,smooth=True,group='Wood',detail=2,uvw=1.35)


def root_slices(z):
    rng = random.Random("sun-dried roots")
    mat = tm.plain("Dried_Root", (.55,.35,.16), rough=.78, noise=.48, scale=93.)
    g = tm.G(mat)
    ci,col = _out_color(g)
    sep = g.node('ShaderNodeSeparateXYZ')
    g.link(g.attr('root_uv'),sep.inputs[0])
    tone = g.ramp(sep.outputs[0], [
        (0.,(.26,.105,.032)),(.21,(.49,.25,.075)),(.28,(.75,.52,.24)),
        (.52,(.62,.4,.18)),(.62,(.44,.21,.057)),(.69,(.87,.67,.39)),
        (.83,(.82,.6,.32)),(.88,(.17,.064,.023)),(1.,(.087,.035,.011))])
    g.link(g.mix(.94,col,tone),ci)
    verts,faces,uv = [],[],[]
    n = 11
    for row,count in enumerate((1,6,11,16,21,7,10)):
        for j in range(count):
            a = math.tau*j/count + row*1.7 + rng.uniform(-.04,.04)
            r = (0,.071,.139,.21,.279,.082,.17)[row] + rng.uniform(-.01,.01)
            h = z + .006*(r/.28)**2 + (.009 if row>=5 else 0.)
            pose = T(r*math.cos(a),r*math.sin(a),h) @ RZ(rng.uniform(0,math.tau)) @ RX(rng.uniform(-.14,.14))
            width = rng.uniform(.031,.046)
            outline = [(width*math.cos(i*math.tau/n)*rng.uniform(.87,1.12),
                        .027*math.sin(i*math.tau/n)*rng.uniform(.89,1.12)) for i in range(n)]
            for k,(scale,d) in enumerate(((.98,-.003),(1.,.006),(.83,.007),(.57,.007),(.2,.007))):
                b = len(verts)
                for i,(u,v) in enumerate(outline):
                    verts.append(tuple(pose @ Vector((scale*u,scale*v,d))))
                    uv.append((scale,0.,0.))
                    if k:
                        l,m = b+i,b+(i+1)%n
                        faces.append((l-n,m-n,m,l))
                if not k:
                    faces.append(tuple(reversed(range(b,b+n))))
            faces.append(tuple(range(b,b+n)))
    o = mesh('Root_Cuts',verts,faces,mat,group='Wood',grain='z',detail=1,uvw=8.)
    set_attr_list(o,'root_uv',uv)


def fill(P, R, x, y, z, Rr, kind):
    """What lies in a tray: a mound (beans, millet; r2 a heaped hill with grains spilt round its foot), a scatter of slices (root), or chillies / herb sprigs."""
    hh = SZ['heap']
    if kind in ('bean', 'millet') and V.get('r2'):
        # Preserve the seeded placement of the next two trays and all lower goods.
        for _ in range(2*(460 if kind=='bean' else 320)):
            R.random()
        grain_pile(P,kind,z,Rr,hh)
        return
    if kind in ('bean', 'millet'):
        prof = [(0., .05), (Rr * .3, .046), (Rr * .6, .033), (Rr * .85, .014), (Rr * .95, .004), (Rr * .95, 0.), (0., 0.)]
        lathe(f'Tray_{kind.title()}', prof[::-1], (x, y, z), P[kind], seg=32, detail=0, group='Wood', grain='z')
        if kind == 'bean':      # loose beans on the mound so it reads as a heap, not a disc
            for k in range(80):
                a = R.uniform(0, math.tau); r = Rr * .9 * math.sqrt(R.random()); hz = z + .05 * (1 - (r / Rr) ** 1.6) + .004
                sphere('Bean', (x + r * math.cos(a), y + r * math.sin(a), hz), .0105, P['bean'], scale=(1.3, .9, .8), seg=6, ring=4, detail=2, group='Wood')
    elif kind == 'root' and V.get('r2'):
        for _ in range(16*5): R.random()
        root_slices(z)
    elif kind == 'root':
        for k in range(16):
            a = R.uniform(0, math.tau); r = Rr * .75 * math.sqrt(R.random())
            cyl('Root_Slice', (x + r * math.cos(a), y + r * math.sin(a), z + .004 + k * .0012), R.uniform(.022, .034), .006, P['root'], verts=8, bevel=0.,
                rot=(R.uniform(-.25, .25), R.uniform(-.25, .25), 0), detail=1, group='Wood')
    elif kind == 'chilli':
        for k in range(22):
            a = R.uniform(0, math.tau); r = Rr * .7 * math.sqrt(R.random()); yaw = R.uniform(0, math.tau)
            d = Vector((math.cos(yaw), math.sin(yaw), 0)); c = Vector((x + r * math.cos(a), y + r * math.sin(a), z + .01 + (k % 2) * .012))
            tube('Chilli', [tuple(c - d * .045), tuple(c + d * .005), tuple(c + d * .045)], .0095, P['chilli'], radii=[1., .85, .22], res=6, detail=1,
                 group='Wood')
    elif kind == 'herb':
        for k in range(8):
            yaw = R.uniform(0, math.tau); d = Vector((math.cos(yaw), math.sin(yaw), 0)); c = Vector((x, y, z + .008)) + d * R.uniform(-.06, .06)
            tube('Herb_Stem', [tuple(c - d * .14), tuple(c + d * .14)], .0025, P['stem'], res=4, detail=1, group='Wood')
            from ti_core import leaf_petal
            for j in range(4):
                b = c + d * (-.1 + j * .07); s = d.cross(Vector((0, 0, 1))) * (1 if j % 2 else -1)
                leaf_petal('Herb_Leaf', tuple(b), tuple(b + (s * .8 + d * .5).normalized() * .05 + Vector((0, 0, .004))), .014, P['leaf'], lift=.2,
                           detail=1, group='Wood', grain='z')


def shelf_goods(P, R):
    v = VAR[V['var']]
    Rt = SZ['tray']; xs = (-.74, 0., .74) if not V.get('r2') else (-.76, 0., .76)
    zsh = V.get('top_Shelf', Z_SHELF) if V.get('r2') else Z_SHELF
    for x, kind in zip(xs, v['trays']):
        if kind is None: continue
        if kind == 'stood':      # leaning against the back pole, standing on its rim
            vc.bamboo_tray(P, (x, PY - .14, Z_SHELF + Rt * .97), R=Rt, tilt=math.radians(-74))
            continue
        x += R.uniform(-.03, .03); y = R.uniform(-.04, .02)
        tilt = math.radians(R.uniform(4, 7)) if V.get('r2') else 0.      # r2: tipped a little toward the customer, like concept 3
        with xf(T(x, y, zsh + .006) @ RZ(R.uniform(0, math.tau)) if not V.get('r2') else T(x, y, zsh + .006 + Rt * math.sin(tilt)) @ RX(tilt)):
            first=len(S['parts'])
            vc.bamboo_tray(P, (0., 0., 0.), R=Rt, tilt=0.)
            if V.get('r2'):
                for o in S['parts'][first:]:
                    o['uvw'] = 10. if o.name.startswith('Bamboo_Tray.') or o.name=='Bamboo_Tray' else 5.
            if V.get('r2'):
                fill(P, R, 0., 0., .012, Rt - .05, kind)
        if not V.get('r2'):
            fill(P, R, x, y, Z_SHELF + .006 + .012, Rt - .05, kind)
    zlo = V.get('top_Low', Z_LOW) if V.get('r2') else Z_LOW
    sb = (1.25, 1.1) if not V.get('r2') else (1.7, 1.55)
    for i in range(v['baskets']):
        x = (-.55, .5)[i] + R.uniform(-.04, .04)
        pos = (x, R.uniform(-.06, .04), zlo + .002)
        if V.get('r2'):
            tied_basket(P, 'Bamboo_Basket', pos, sb[i], ('low','rib')[i])
        else:
            vc.bamboo_basket(P, 'Bamboo_Basket', pos, s=sb[i])
        if i == 0 and v['cloth']:
            s = sb[0]; zr = zlo + .002 + .224 * s
            def fn(u, w, x=x, zr=zr):
                a = (u - .5) * 2.4; rr = .2 * s * w
                p = Vector((x + rr * math.cos(a + 1.2) * 1.15, rr * math.sin(a + 1.2) * .9 - .02, zr + .012 - .02 * w * w))
                if w > .82: p.z -= (w - .82) * .5
                return tuple(p)
            sheet('Basket_Cloth', 8, 6, fn, P['cloth'], solid=.003, detail=1, group='Wood')


def growth(P, R):
    for sx in (-1, 1):
        for sy in (-1, 1):
            for _ in range(2):
                FP.grass_tuft('Foot_Grass', (sx * PX + R.uniform(-.1, .1), sy * PY + R.uniform(-.1, .1), 0.), R.randint(4, 7), R.uniform(.1, .2),
                              P['grass'], R, lean=.3, detail=1, spread=.03)


def collision():
    Vv, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(Vv, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(-PX - RU - .05, PX + RU + .05, -PY - RU - .06, PY + RU + .06, 0., H)
    return Vv, F


def _setup(var):
    V.clear(); V['var'] = var; V['r2'] = bool(VAR[var].get('r2'))
    global RU
    SZ.clear(); SZ.update(SZ_R2 if V['r2'] else SZ_V1); RU = SZ['RU']


def palette_for(var):
    def pal():
        _setup(var)
        return palette()
    return pal


def build_for(var):
    def build(P):
        _setup(var)
        V['var'] = var
        R = random.Random(f'MS04_0{var}')
        frame(P, R)
        if var == 1:
            hanging(P, random.Random('MS04_01_drying'))
            # Keep v002 trays, grains, sacks and baskets identical after changing the bunch count.
            for _ in range(3774):
                R.getrandbits(32)
        else:
            hanging(P, R)
        shelf_goods(P, R); growth(P, R)
        if V.get('r2'): r2_ground(P, R)
        socket('Socket_Front', (0., -PY - .45, 0.), rot=(0, 0, math.pi))
        socket('Socket_ShelfTop', (0., 0., Z_SHELF))
        S['collision_mesh'] = collision()
        S['prop'] = dict(kind='ms04')
    return build


def checks(aid, check, cfg):
    import ti_pipeline as pl
    objs = list(S['lods'][0].values()); lo, hi = pl.eval_bounds(objs); d = hi - lo
    if V.get('r2'):      # r2: baskets and sacks stand round the rack on the ground, so the footprint is wider than the 2.5 x 1 m rack
        check('size_2p5_1_2', abs(d.z - H) < .1 and d.x < 4.0 and d.y < 2.0, {'dims_m': [round(v, 3) for v in d], 'design_m': [XL, YD, H],
                                                                             'note': 'rack 2.5 x 1 x 2 m; ground baskets and a sack round it'})
    else:
        check('size_2p5_1_2', abs(d.x - XL) < .15 and abs(d.y - YD) < .2 and abs(d.z - H) < .1, {'dims_m': [round(v, 3) for v in d], 'design_m': [XL, YD, H]})
    check('hanging_goods_clear_of_shelf', V.get('low', 9.) > Z_SHELF + .1, {'lowest_hanging_m': round(V.get('low', 9.), 3), 'shelf_top_m': Z_SHELF})
    return {'shelf_top_m': Z_SHELF, 'hang_pole_m': Z_HANG}


NOTES = {
    1: '竹架貨台（照三視圖 MS04-cand-2）：四根立竹、前上方一根掛竿伸出立竹外，頂上側竿和後竿、背面交叉斜撐，每個接點用麻繩綁；0.8 m 一層竹板放三個竹盤（紅豆、小米、乾根切片），0.2 m 下層兩個竹簍（一個蓋布）。掛竿上一排倒掛的藥草束（綠葉、黃花、薰衣草紫）和兩串乾辣椒。',
    2: '竹架貨台（只賣藥草）：同 MS04_01 的竹架，掛竿上全是藥草束，竹盤放乾根片、攤開的藥草和小米，下層一個竹簍。',
    3: '竹架貨台（辣椒和玉米）：掛竿上多串乾辣椒、兩束乾玉米，竹盤放紅豆、乾辣椒和小米。',
    4: '竹架貨台（收攤後）：掛竿上只剩幾束，一個竹盤立起來靠在後面，一個竹盤放根片，下層一個空竹簍。',
}


def register(ASSETS):
    common = dict(kind='ms04', palette=palette, tex=1024, ver='v001', ref='MS04/MS04-cand-2', slot='A1_QingxiVillage_StallRack', minTier='standard',
                  clamp_max=.03, limit=(2.62, 1.2, 2.05), atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']},
                  origin='footprint centre at ground level (z = 0 under the uprights); the customer side faces -Y',
                  based_on='concept 3 (right, the bamboo rack hung with herb bundles) and the MS04 sizes; materials and part builders from art/source/village-houses-b/ (Josh)',
                  method=('procedural mesh construction (art/source/a1-creek-stall-gate-c/ms04.py on the village-houses-b kit: cr_parts bamboo culms and '
                          'lashings, vh_court trays and baskets, vl_lived corn); procedural shaders baked to one 1024 atlas'))
    names = {1: 'MS04_01_HerbRack', 2: 'MS04_02_HerbRackHerbs', 3: 'MS04_03_HerbRackChilli', 4: 'MS04_04_HerbRackClosed'}
    zh = {1: '竹架貨台', 2: '竹架貨台（藥草）', 3: '竹架貨台（辣椒玉米）', 4: '竹架貨台（收攤）'}
    for k, aid in names.items():
        ASSETS[aid] = dict(common, zh=zh[k], build=build_for(k), palette=palette_for(k), note=NOTES[k])
    # r2 (12-13, #165): MS04_01 first, as a new version; the ground goods widen the footprint
    ASSETS['MS04_01_HerbRack'].update(ver='v003', tex=2048, method=common['method'].replace('1024','2048'),   # 3.9 m with the ground goods: at 1024 the basket and sack weave baked away
                                      box=((-2.05, -1.42, 0.), (2.05, .62, 2.05)),
                                      note=NOTES[1] + ' v003（#165 複審）：竹竿加粗到 6–8 cm、竹盤加大並堆成小山、7 束長約 50–60 cm 的乾藥草（葉束 23 枝、黃花 21 枝、紫穗 29 枝）與兩串辣椒、下層和地上各兩個竹簍，分別做高低提把、直篾和菱形交叉篾，另有兩袋穀子。')
