"""YP06 split-bamboo drying mat, flat and rolled (C's 11/28 A1 pack, batch C; the yard), on Josh's village-houses-b kit.

Work pack: 2 x 3 m; flat and rolled; the flat ones carry a layer of grain or chillies. Three-view: art/references/YP06/ (cand-4): a
herringbone (twill) weave of pale split bamboo, a border of thin bamboo rods along all four edges lashed at intervals, half of it under a
thin layer of rice raked into gentle waves; beside it the same mat rolled into a 2 m roll tied with two ropes.
Origin: footprint centre, z = 0 on the ground; the mat's long side along Y.
"""
import math, random
from mathutils import Vector
from ti_core import S, socket
from cr_parts import pole, rope, set_attr_list
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
from yc_common import Acc, nz, smooth

MW, ML, MT = 2.0, 3.0, .006       # mat width (X), length (Y), thickness
V = {}


def palette():
    P = {}
    P['mat'] = mm.weave('Mat_Weave', (.55, .37, .1), (.15, .085, .022), reed=.04, block=.12, green_cast=.12, wobble=.006, strip_var=.35)
    P['rod'] = cm.culm('Border_Rod', green=(.12, .1, .04), straw=(.36, .26, .11), mud_h=0.)
    P['twine'] = mm.hemp('Hemp_Twine', (.2, .14, .065), twist=220.0)
    P['rope'] = tm.straw('Straw_Rope', (.3, .23, .11), (.12, .08, .035))
    P['rice'] = grain_mat('Paddy_Rice', (.62, .36, .035), (.3, .14, .01))
    P['bean'] = grain_mat('Soy_Beans', (.55, .44, .2), (.24, .17, .06), scale=260.)
    P['chilli'] = tm.plain('Dried_Chilli', (.42, .035, .016), rough=.38, noise=.45, scale=30.)
    P['chilli_stem'] = tm.plain('Chilli_Stem', (.07, .07, .025), rough=.7, noise=.3)
    P['rake'] = __import__('vh_wood').old_wood('Rake_Wood', (.07, .045, .026), (.24, .16, .09), weather=(.2, .17, .13), grey=.3, ground_h=0., wear=.7, sheen=.3)
    return P


def grain_mat(name, light, dark, scale=420.):
    """Spread grain: fine kernel speckle over broad patches, darker in the raked troughs (AO), a kernel bump."""
    m, g = tm._new(name, 'Main')
    P = g.geo('Position'); n = g.noise(P, scale, 2, .6); big = g.noise(P, 6., 3, .5)
    col = g.ramp(g.math('ADD', g.math('MULTIPLY', n, .65), g.math('MULTIPLY', big, .35)), [(.32, dark), (.68, light)])
    ao = g.ao(.05)
    col = g.mul(1.0, col, g.ramp(ao, [(0, (.3, .25, .2)), (1, (1, 1, 1))]))
    tm._finish(g, col, .75, 0.0, g.bump(n, .9, .002), spec=.2)
    return m


def lie(x, y):
    """The mat follows a slightly uneven yard: a few millimetres of rise and fall, the edges curling up a touch."""
    e = min(MW / 2 - abs(x), ML / 2 - abs(y))
    return .001 + .006 * (nz(x * .9, y * .9, 1.) + .5) + .012 * (1 - smooth(0., .12, e))   # the underside dips just under z = 0 (flattened by the clamp)


def flat_mat(P, R):
    a = Acc()
    nx, ny = 24, 36
    a.grid(lambda u, v: (-MW / 2 + MW * u, -ML / 2 + ML * v, lie(-MW / 2 + MW * u, -ML / 2 + ML * v)), nx, ny)
    o = a.build('Mat', P['mat'], solid=MT, group='Main', grain='y')
    set_attr_list(o, 'wuv', [((v.co.x + v.co.y) * .7071, (v.co.y - v.co.x) * .7071, 0.) for v in o.data.vertices])
    border(P, R)


def border(P, R):
    """Thin bamboo rods along the four edges, a pair (one over, one under) lashed with hemp every 0.4 m; the corners overlap."""
    r = .016
    for sx in (-1, 1):
        x = sx * (MW / 2 - .006)
        pole(f'Rod_Long_{sx}', (x, -ML / 2 - .03, lie(x, -ML / 2) + r + .002), (x, ML / 2 + .03, lie(x, ML / 2) + r + .002), r, r * .9, P['rod'], node_gap=.4,
             seed=R.randrange(99), seg=7, group='Main')
    for sy in (-1, 1):
        y = sy * (ML / 2 - .006)
        pole(f'Rod_Short_{sy}', (-MW / 2 - .03, y, lie(-MW / 2, y) + r + .006), (MW / 2 + .03, y, lie(MW / 2, y) + r + .006), r, r * .9, P['rod'], node_gap=.4,
             seed=R.randrange(99), seg=7, group='Main')
    from cr_parts import lash
    for sx in (-1, 1):
        x = sx * (MW / 2 - .006)
        for k in range(7):
            y = -ML / 2 + .2 + k * (ML - .4) / 6
            lash('Rod_Lash', (x, y, lie(x, y) + r), (0, 1, 0), r + .002, .022, .0028, P['twine'], turns=3, seg=4, step=.02)
    for sy in (-1, 1):
        y = sy * (ML / 2 - .006)
        for k in range(5):
            x = -MW / 2 + .2 + k * (MW - .4) / 4
            lash('Rod_Lash', (x, y, lie(x, y) + r + .004), (1, 0, 0), r + .002, .022, .0028, P['twine'], turns=3, seg=4, step=.02)


def grain_layer(P, R, mat, y0, y1, h=.024, name='Rice'):
    """A thin layer spread with a rake: waves across the mat (along X), ragged at its edges."""
    a = Acc(); x0, x1 = -MW / 2 + .07, MW / 2 - .07
    def fn(u, v):
        x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * v
        e = min(x - x0, x1 - x, y - y0, y1 - y) + .02 * nz(x * 6, y * 6, 3.)
        f = smooth(-.01, .08, e)
        wave = (.5 + .5 * math.sin(y / .13 * math.pi + .5 * math.sin(x * 2.3))) ** 1.5
        return (x, y, lie(x, y) + MT / 2 + .0015 + f * (h * (.3 + .7 * wave) + .003 * nz(x * 11, y * 11, 7.)))
    a.grid(fn, 34, int(abs(y1 - y0) / .022))
    a.build(name, mat, group='Main', detail=0)


def chillies(P, R, y0, y1, n=420):
    a, st = Acc(), Acc()
    x0, x1 = -MW / 2 + .1, MW / 2 - .1
    for k in range(n):
        x = R.uniform(x0, x1); y = R.uniform(y0, y1); yaw = R.uniform(0, math.tau); d = Vector((math.cos(yaw), math.sin(yaw), 0)); sd = Vector((-d.y, d.x, 0))
        Lc = R.uniform(.07, .11); z = lie(x, y) + MT / 2 + .009 + (.012 if R.random() < .3 else 0.)
        bend = R.uniform(-.015, .015); c = Vector((x, y, z))
        a.tube([c - d * Lc / 2, c + sd * bend, c + d * Lc / 2 - Vector((0, 0, .003))], [.0095, .0085, .002], sides=5, cap=True)
        st.tube([c - d * (Lc / 2 + .004), c - d * (Lc / 2 + .016) + Vector((0, 0, .005))], [.003, .0025], sides=4)
    a.build('Chilli', P['chilli'], group='Main')
    st.build('Chilli_Stem', P['chilli_stem'], group='Main', detail=1)


def rake(P, R, x, y, yaw):
    """A wooden grain rake left lying on the mat: a toothed head and a long handle."""
    from cr_parts import rbox
    d = Vector((math.cos(yaw), math.sin(yaw), 0)); sd = Vector((-d.y, d.x, 0)); z = lie(x, y) + MT / 2 + .03
    rbox('Rake_Head', (x, y, z), (.06, .5, .035), P['rake'], r=.006, seed=3, rot=(0, 0, yaw), group='Main')
    a = Acc(); h0 = Vector((x, y, z)) + d * .03; h1 = h0 + d * 1.3 + Vector((0, 0, -.012))
    a.tube([h0, (h0 + h1) / 2, h1], [.014, .015, .014], sides=8); a.build('Rake_Handle', P['rake'], group='Main', grain=tuple(d))


def roll(P, R, upright=False):
    """The mat rolled from its short side into a 2 m roll (outer radius about 0.12 m), tied with two straw ropes; the spiral shows at
    both ends. Lying: along X; upright: standing on one end."""
    turns, r0, r1 = 4.2, .035, .115
    a = Acc()
    L = MW
    def P_(u, v):        # u along the spiral, v along the roll
        t = u * turns * math.tau; r = r0 + (r1 - r0) * u
        return Vector((-L / 2 + L * v, r * math.cos(t), r * math.sin(t)))
    a.grid(lambda u, v: P_(u, v), 140, 10)
    o_r = r1
    V['roll_r'] = o_r
    def place(q):
        q = Vector(q)
        if upright: return (q.y, q.z, q.x + L / 2 - .002)
        return (q.x, q.y, q.z + o_r + .002)
    a.V = [place(q) for q in a.V]
    o = a.build('Mat_Roll', P['mat'], solid=MT, group='Main')
    set_attr_list(o, 'wuv', [((c[0] + c[1]) * 2. * .7071, (c[1] - c[0]) * 2. * .7071, 0.) for c in a.C])
    for k, x in enumerate((-.55, .55)):
        pts = []
        for i in range(13):
            t = i / 12 * math.tau
            pts.append(place((x + .004 * math.sin(t * 2), (o_r + .006) * math.cos(t), (o_r + .006) * math.sin(t))))
        rope(f'Roll_Rope_{k}', pts, .0075, P['rope'], group='Main', detail=0, curve=3)
        tail = [place((x, (o_r + .01) * math.cos(-.4), (o_r + .01) * math.sin(-.4))), place((x + .02, (o_r + .06) * math.cos(-.55), (o_r + .04) * math.sin(-.6))),
                place((x + .05, o_r + .07, -o_r * .7))]
        rope(f'Roll_Knot_{k}', tail, .006, P['rope'], group='Main', detail=1)


VAR = {1: ('MatFlat', '曬穀竹蓆（攤平、空）'), 2: ('MatRice', '曬穀竹蓆（鋪稻穀，照三視圖）'), 3: ('MatChilli', '曬穀竹蓆（曬辣椒）'), 4: ('MatBeans', '曬穀竹蓆（曬黃豆）'),
       5: ('MatRolled', '曬穀竹蓆（捲起橫放）'), 6: ('MatRolledUpright', '曬穀竹蓆（捲起立著）')}


def build_for(var):
    def build(P):
        V.clear(); R = random.Random(f'YP06_{var:02d}')
        if var <= 4:
            flat_mat(P, R)
            if var == 2:
                grain_layer(P, R, P['rice'], -ML / 2 + .07, .35); rake(P, R, .55, .9, math.pi)
            elif var == 3:
                chillies(P, R, -ML / 2 + .12, ML / 2 - .12)
            elif var == 4:
                grain_layer(P, R, P['bean'], -ML / 2 + .07, ML / 2 - .07, h=.018, name='Soy_Beans')
        else:
            roll(P, R, upright=var == 6)
            r = V['roll_r']; Vv, F = [], []
            if var == 5:
                FP.hull_loft(Vv, F, [[(x, -r, 0.), (x, r, 0.), (x, r, 2 * r), (x, -r, 2 * r)] for x in (-MW / 2, MW / 2)])
            else:
                FP.hull_loft(Vv, F, [[(r * math.cos(a), r * math.sin(a), z) for a in [k * math.tau / 10 for k in range(10)]] for z in (0., MW)])
            S['collision_mesh'] = (Vv, F)
        S['prop'] = dict(kind='yp06')
    return build


def checks(aid, check, cfg):
    import ti_pipeline as pl
    lo, hi = pl.eval_bounds([o for g, o in S['lods'][0].items()])
    var = int(aid[5:7]); d = hi - lo
    if var <= 4:
        ok = abs(d.x - MW) < .1 and abs(d.y - ML) < .1 and d.z < .08
        check('mat_2_by_3_flat', ok, {'size_m': [round(v, 3) for v in d], 'design_m': [MW, ML], 'note': 'border rods reach 3 cm past the mat at the corners'})
    else:
        L = d.z if var == 6 else d.x
        check('roll_2m', abs(L - MW) < .1, {'roll_length_m': round(L, 3), 'design_m': MW})
    return {'mat_m': [MW, ML]}


NOTES = {
    1: '曬穀竹蓆（攤平、空的）：2 × 3 m，淺黃竹篾編成人字紋，蓆子很薄、跟著地面微微起伏、邊緣略翹；四邊夾一圈細竹竿，每隔約 0.4 m 用麻繩綁住。',
    2: '曬穀竹蓆（照三視圖 YP06-cand-4）：同 YP06_01，大半張鋪一層稻穀、用耙子耙成一道道波紋，另一頭空著；上面放一支木耙。',
    3: '曬穀竹蓆：同 YP06_01，滿滿攤著乾辣椒（約 420 根，部分疊兩層）。',
    4: '曬穀竹蓆：同 YP06_01，攤著一層黃豆。',
    5: '曬穀竹蓆捲起來橫放：捲成長 2 m、粗約 0.24 m 的一捲，兩端看得到螺旋，兩道草繩綁住。',
    6: '曬穀竹蓆捲起來立著：同 YP06_05，立在地上（高 2 m）。',
}


def register(ASSETS):
    common = dict(kind='yp06', palette=palette, tex=1024, ver='v001', ref='YP06/YP06-cand-4', slot='A1_QingxiVillage_DryingMat', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin='footprint centre, z = 0 on the ground; the mat\'s long side along Y',
                  based_on='three-view YP06 (cand-4; the fold after cand-3); weave, bamboo and hemp materials from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp06.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh) in VAR.items():
        if var <= 4: box = ((-1.06, -1.56, 0.), (1.06, 1.56, .12)); extra = {'no_collision': True}
        elif var == 5: box = ((-1.05, -.25, 0.), (1.05, .25, .3)); extra = {}
        else: box = ((-.25, -.25, 0.), (.25, .25, 2.1)); extra = {}
        ASSETS[f'YP06_{var:02d}_{name}'] = dict(common, zh=zh, build=build_for(var), box=box, limit=tuple(b - a for a, b in zip(*box)), note=NOTES[var], **extra)
