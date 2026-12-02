"""YP04 stone mortar and wooden pestle (C's 11/28 A1 pack, batch C; a yard corner), on Josh's village-houses-b kit.

Work pack: 0.5 m. Three-view: art/references/YP04/ (cand-3): a squat block of grey granite, roughly rounded with chisel facets, a deep
round bowl in the top, the rim worn smooth, moss and soil at the foot; a pestle about 1 m long with a heavier rounded end, polished in
the middle where it is held, leaning on the mortar.
Origin: the mortar's footprint centre, z = 0 on the ground.
"""
import math, random
from mathutils import Vector, noise
from ti_core import S, socket
from cr_parts import rbox
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import vh_wood as vw
from yc_common import Acc, smooth, nz

V = {}


def palette():
    P = {}
    P['stone'] = cm.stone('Mortar_Granite', light=(.17, .15, .12), dark=(.07, .062, .052), ochre=(.26, .19, .12), moss=1., lichen=.7, crack=.6, wet_z=.05)
    P['stone_old'] = cm.stone('Mortar_Granite_Old', light=(.14, .135, .115), dark=(.055, .055, .047), ochre=(.18, .17, .12), moss=1.6, lichen=1., crack=.8, wet_z=.07)
    P['pestle'] = vw.old_wood('Pestle_Wood', (.08, .045, .022), (.3, .19, .1), weather=(.22, .17, .11), grey=.2, ground_h=.1, checks=1., wear=.8, sheen=.4)
    P['rice'] = tm.plain('Husked_Rice', (.6, .55, .42), rough=.6, noise=.6, scale=320., bump=.8)
    P['water'] = tm.plain('Rain_Water', (.03, .035, .03), rough=.08, noise=.2, scale=6.)
    P['leaf'] = cm.weed_leaf('Fallen_Leaf', (.2, .12, .04), (.3, .2, .06), (.25, .22, .08))
    P['grass'] = cm.weed_leaf('Foot_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    P['moss'] = cm.moss_tuft('Foot_Moss', soft=True)
    return P


def mortar(P, R, s=1., old=False):
    """Surface of revolution (outer wall, worn rim, bowl) displaced by broad lumps and chisel facets; flat underside sunk 2 cm."""
    Ro, Ht = .245 * s, .5 * s              # outer radius, height
    Ri, D = .15 * s, .27 * s               # bowl radius at the rim, depth
    # profile from the underside centre out, up the wall, over the rim, down the bowl to its centre: (r, z, facet weight)
    prof = [(.004, -.02, 0.), (Ro * .86, -.02, 0.), (Ro * .93, .01, .4), (Ro * .99, .08, 1.), (Ro * 1.02, .22, 1.), (Ro * 1.0, .36, 1.),
            (Ro * .97, Ht - .06 * s, 1.), (Ro * .93, Ht - .015 * s, .5), (Ro * .86, Ht, .15), (Ri + .03 * s, Ht + .002, .1), (Ri + .008 * s, Ht - .008 * s, .1),
            (Ri, Ht - .05 * s, .2), (Ri * .93, Ht - D * .45, .25), (Ri * .72, Ht - D * .8, .2), (Ri * .38, Ht - D * .97, .1), (.004, Ht - D, 0.)]
    sd = R.uniform(0, 50)
    def fn(u, v):
        f = v * (len(prof) - 1); i = min(int(f), len(prof) - 2); t = f - i
        r = prof[i][0] + (prof[i + 1][0] - prof[i][0]) * t; z = prof[i][1] + (prof[i + 1][1] - prof[i][1]) * t
        w = prof[i][2] + (prof[i + 1][2] - prof[i][2]) * t
        a = u * math.tau; c, sn = math.cos(a), math.sin(a)
        q = Vector((c * 2.2 + sd, sn * 2.2, z * 4.))
        lump = .016 * s * noise.noise(q) + .006 * s * noise.noise(q * 3.1)
        facet = .022 * s * noise.cell(Vector((c * 3.5 + sd, sn * 3.5, z * 6.)))           # flat chisel facets
        r = max(0., r + (lump + facet - .006 * s) * w)
        if old and z > .05: r -= .006 * s * w * smooth(.3, .8, noise.noise(q * 2.) + .5)
        return (c * r, sn * r, z)
    a = Acc(); a.grid(fn, 40, 56, closed_u=True)
    o = a.build('Mortar', P['stone_old'] if old else P['stone'], group='Main', grain='z')
    V['mortar'] = dict(Ro=Ro, Ht=Ht, Ri=Ri, D=D)
    return o


def pestle(P, R, foot, top, L_bulb=.24, r=.033, rb=.072):
    """A turned wooden pestle from foot (the heavy end) to top: a bulb, a long shaft swelling slightly, a rounded top."""
    A, B = Vector(foot), Vector(top); ax = (B - A); L = ax.length; ax.normalize()
    pts, rad = [], []
    for k in range(24):
        t = k / 23; d = t * L
        if d < L_bulb: rr = rb * math.sin(math.pi / 2 * min(1., .25 + d / (L_bulb * .55))) if d < L_bulb * .55 else rb - (rb - r) * smooth(L_bulb * .55, L_bulb, d)
        else: rr = r * (1 + .08 * math.sin(math.pi * (d - L_bulb) / (L - L_bulb)))
        if t > .97: rr *= .78 + .22 * (1 - (t - .97) / .03)
        pts.append(A + ax * d); rad.append(rr)
    pts[0] = A + ax * .004; rad[0] = rb * .45
    a = Acc(); a.tube(pts, rad, sides=12)
    return a.build('Pestle', P['pestle'], grain=tuple(ax), group='Main')


def rice(P, R):
    m = V['mortar']; z0 = m['Ht'] - m['D'] * .45
    rr = m['Ri'] * .92
    a = Acc()
    a.grid(lambda u, v: (math.cos(u * math.tau) * rr * v, math.sin(u * math.tau) * rr * v,
                         z0 + .025 * (1 - v * v) + .004 * nz(math.cos(u * math.tau) * v * 9, math.sin(u * math.tau) * v * 9, 3.)), 24, 6, closed_u=True)
    a.build('Rice', P['rice'], group='Main', detail=1)


def rain(P, R):
    m = V['mortar']; z0 = m['Ht'] - m['D'] * .62; rr = m['Ri'] * .82
    a = Acc(); a.grid(lambda u, v: (math.cos(u * math.tau) * rr * v, math.sin(u * math.tau) * rr * v, z0), 24, 3, closed_u=True)
    a.build('Rain_Water', P['water'], group='Main', detail=1)
    for k in range(3):
        c = Vector((R.uniform(-.06, .06), R.uniform(-.06, .06), z0 + .002)); d = Vector((math.cos(k * 2.1), math.sin(k * 2.1), 0))
        from ti_core import leaf_petal
        leaf_petal('Fallen_Leaf', tuple(c - d * .025), tuple(c + d * .03), .014, P['leaf'], lift=.1, group='Main', detail=1)


def foot(P, R, old):
    m = V['mortar']
    for k in range(9 if old else 6):
        a = R.uniform(0, math.tau); r = m['Ro'] + R.uniform(.0, .05)
        FP.grass_tuft('Foot_Grass', (r * math.cos(a), r * math.sin(a), 0.), R.randint(4, 7), R.uniform(.07, .16), P['grass'], R, lean=.45, detail=2, spread=.03)
    for k in range(3 if old else 2):
        a = R.uniform(0, math.tau)
        FP.moss_patch('Foot_Moss', (m['Ro'] * 1.01 * math.cos(a), m['Ro'] * 1.01 * math.sin(a), .05 + .03 * k), (math.cos(a), math.sin(a), 0), .07 * (1.3 if old else 1),
                      P['moss'], seed=R.randrange(99), detail=1)


VAR = {1: ('MortarPestle', '石臼與木杵（照三視圖）', 1.), 2: ('MortarRice', '石臼（舂米中）', 1.), 3: ('MortarOld', '舊石臼（積雨水）', 1.), 4: ('MortarLarge', '大石臼與長杵', 1.2)}


def build_for(var):
    def build(P):
        V.clear(); R = random.Random(f'YP04_{var:02d}')
        name, zh, s = VAR[var]
        mortar(P, R, s, old=var == 3)
        m = V['mortar']
        if var == 1:      # leaning on the mortar's right side, bulb on the ground
            pestle(P, R, (m['Ro'] + .22, -.02, .0), (m['Ro'] - .08, .02, .96))
        elif var == 2:    # standing in the bowl, leaning on the rim
            rice(P, R)
            pestle(P, R, (0., 0., m['Ht'] - m['D'] * .45 + .02), (.27, .08, 1.15))
        elif var == 3:
            rain(P, R)
        else:
            pestle(P, R, (m['Ro'] + .17, .02, .0), (m['Ro'] - .1, .04, 1.36), L_bulb=.28, r=.036, rb=.08)
        foot(P, R, var == 3)
        socket('Socket_Bowl', (0., 0., m['Ht'] - m['D']))
        Vv, F = [], []
        FP.hull_loft(Vv, F, [[(m['Ro'] * math.cos(a), m['Ro'] * math.sin(a), z) for a in [k * math.tau / 10 for k in range(10)]] for z in (0., m['Ht'])])
        S['collision_mesh'] = (Vv, F)
        S['prop'] = dict(kind='yp04')
    return build


def checks(aid, check, cfg):
    from vl_checks import _bvh
    objs = [o for g, o in S['lods'][0].items() if not g.startswith('Detail_')]
    cast = _bvh(objs)
    s = VAR[int(aid[5:7])][2]
    rim = cast((-.2 * s, 0., 3.), (0, 0, -1)); bowl = cast((-.07, -.06, 3.), (0, 0, -1))   # off the pestle, which leans out toward +x
    rz = round(rim[0].z, 3) if rim else None; bz = round(bowl[0].z, 3) if bowl else None
    check('mortar_height_and_bowl', rz is not None and abs(rz - .5 * s) < .04 and bz is not None and bz < rz - .05,
          {'rim_z_m': rz, 'design_m': .5 * s, 'first_hit_in_the_bowl_z_m': bz, 'note': 'the bowl probe may land on rice / rain water / the pestle'})
    return {'mortar_height_m': .5 * s}


NOTES = {
    1: '石臼與木杵（照三視圖 YP04-cand-3）：灰色花崗岩鑿成的矮圓柱，高 0.5 m、寬約 0.5 m，表面有鑿面和起伏，口沿磨圓，碗形深凹約 0.27 m；底部有苔、雜草。木杵約 1 m，一頭粗圓（杵頭）著地，中段握的地方磨亮，斜靠在臼的右邊。',
    2: '石臼舂米中：同一個石臼，臼裡有米，木杵插在臼裡、靠在口沿上。',
    3: '舊石臼：沒有杵，青苔和地衣多、口沿磨得更凹，臼底積了雨水和幾片落葉。',
    4: '大石臼與長杵：放大 1.2 倍（高 0.6 m），杵長約 1.4 m，靠在臼邊。',
}


def register(ASSETS):
    common = dict(kind='yp04', palette=palette, tex=1024, ver='v001', ref='YP04/YP04-cand-3', slot='A1_QingxiVillage_Mortar', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin="the mortar's footprint centre, z = 0 on the ground",
                  based_on='three-view YP04 (cand-3); materials (cr_mats stone, vh_wood) from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp04.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh, s) in VAR.items():
        ASSETS[f'YP04_{var:02d}_{name}'] = dict(common, zh=zh, build=build_for(var), box=((-.45 * s, -.4 * s, 0.), (.55 * s, .4 * s, 1.5)), limit=(1. * s, .8 * s, 1.5),
                                                 note=NOTES[var])
