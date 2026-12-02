"""YP07 potted plants (C's 11/28 A1 pack, batch C; window sills and wall tops; concept 2), on Josh's village-houses-b kit.

Work pack: clay pots and wooden tubs with spring onions, herbs and small flowers, 0.3-0.6 m, for window sills and wall tops.
Three-view: art/references/YP07/ (cand-4): an unglazed reddish terracotta pot with a thick rolled rim and spring onions, a dark-brown
glazed pot with a bushy perilla (leaves purple underneath), a long low planter box of weathered planks with small white and pink flowers;
worn rims with chips and moss, soil showing.
Origin: footprint centre, z = 0 on the sill / ground.
"""
import math, random
from mathutils import Vector
from ti_core import S, socket
from cr_parts import rbox, between
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
import vh_wood as vw
from yc_common import Acc, revolve, disc, nz, smooth, veg_leaf, stalk, tub

V = {}


def palette():
    P = {}
    P['terra'] = cm.clay('Terracotta', body=(.26, .1, .045), glaze=(.2, .08, .036))
    P['glazed'] = cm.clay('Glazed_Pot', body=(.2, .1, .05), glaze=(.07, .035, .018))
    P['box'] = vw.old_wood('Planter_Plank', (.07, .05, .035), (.22, .17, .12), weather=(.19, .18, .16), grey=.6, ground_h=.05, checks=1.2, wear=.5)
    P['tub'] = vw.old_wood('Planter_Tub', (.075, .045, .025), (.25, .16, .085), weather=(.2, .16, .11), grey=.3, ground_h=.05, checks=.7, wear=.6, period=.03)
    P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.09, .085, .05), straw=(.32, .24, .12))
    P['soil'] = mm.soil('Pot_Soil')
    P['scallion'] = stalk('Scallion_Leaf', (.42, .45, .3), (.06, .17, .03), (.07, .2, .04), rough=.4)
    P['scallion_w'] = stalk('Scallion_Base', (.3, .26, .18), (.46, .47, .37), (.3, .4, .17), rough=.45)
    P['perilla'] = veg_leaf('Perilla_Leaf', (.06, .035, .03), (.045, .1, .028), (.06, .11, .035), rib=(.13, .06, .08), rib_w=.05, rim=(.12, .045, .07), crinkle=1.)
    P['mint'] = veg_leaf('Mint_Leaf', (.03, .075, .02), (.05, .14, .03), (.08, .19, .04), rib=(.08, .17, .05), rib_w=.05, crinkle=1.2)
    P['stem'] = stalk('Herb_Stem', (.08, .07, .04), (.06, .12, .03), (.08, .16, .04), rough=.6)
    P['petal_w'] = tm.plain('Petal_White', (.72, .7, .62), rough=.6, noise=.25, scale=60.)
    P['petal_p'] = tm.plain('Petal_Pink', (.68, .3, .38), rough=.6, noise=.3, scale=60.)
    P['flower_eye'] = tm.plain('Flower_Eye', (.6, .42, .05), rough=.7, noise=.4, scale=80.)
    P['flower_leaf'] = veg_leaf('Flower_Leaf', (.03, .08, .02), (.05, .13, .03), (.08, .17, .04), crinkle=.5)
    P['moss'] = cm.moss_tuft('Rim_Moss', soft=True)
    P['grass'] = cm.weed_leaf('Pot_Weed', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    P['plank'] = vw.old_wood('Sill_Plank', (.065, .045, .03), (.2, .15, .1), weather=(.18, .17, .15), grey=.5, ground_h=0., wear=.5)
    return P


# ------------------------------------------------------------------ pots
def terracotta(P, R, c, H, name='Pot', broken=False):
    """Unglazed pot: tapering wall, a thick rolled rim, a drainage foot; chips in the rim. Returns (soil z, inner radius at the soil)."""
    Rt = H * .52; Rb = Rt * .7
    prof = [(.004, .0), (Rb - .01, .0), (Rb, .008), (Rt * .93, H * .8), (Rt * .97, H * .83), (Rt * 1.04, H * .86), (Rt * 1.05, H * .95), (Rt * 1.0, H),
            (Rt * .9, H), (Rt * .87, H * .93), (Rt * .85, H * .82), (Rb * .92, H * .1), (.004, H * .1)]
    sd = R.uniform(0, 40)
    def rfn(r, z, a, v):
        r += .002 * nz(math.cos(a) * 3 + sd, math.sin(a) * 3, z * 9)
        return r
    acc = Acc(); revolve(acc, c, prof, 36, rfn)
    if broken:   # a big piece gone from the rim on one side
        cx, cy, cz = c
        for i, (x, y, z) in enumerate(acc.V):
            a = math.atan2(y - cy, x - cx)
            cut = max(0., math.cos(a - .6) - .55) / .45
            top = cz + H - cut * H * .45 * (1 + .25 * math.sin(a * 9))
            if z > top: acc.V[i] = (x, y, top)
    acc.build(name, P['terra'], recalc=True, group='Main', grain='z')
    for k in range(2):
        a = R.uniform(0, math.tau)
        FP.moss_patch('Rim_Moss', (c[0] + Rt * 1.04 * math.cos(a), c[1] + Rt * 1.04 * math.sin(a), c[2] + H * .3), (math.cos(a), math.sin(a), 0), .035,
                      P['moss'], seed=R.randrange(99), detail=2)
    return c[2] + H * .82, Rt * .86


def glazed(P, R, c, H, name='Glazed_Pot'):
    """Dark-brown glazed pot: a full round belly, a short neck and a lipped mouth (cr_mats clay: glaze down to a wavering line, bare foot)."""
    Rm = H * .55
    prof = [(.004, .0), (Rm * .62, .0), (Rm * .66, .01), (Rm * .95, H * .3), (Rm * 1.0, H * .55), (Rm * .9, H * .8), (Rm * .78, H * .9), (Rm * .8, H * .96),
            (Rm * .78, H), (Rm * .7, H), (Rm * .69, H * .9), (Rm * .72, H * .8), (Rm * .6, H * .2), (.004, H * .2)]
    acc = Acc(); revolve(acc, c, prof, 36)
    o = acc.build(name, P['glazed'], recalc=True, group='Main', grain='z')
    from cr_parts import set_float
    seed = R.uniform(0, 9)
    set_float(o, 'gmask', lambda co: 1. if co.z > c[2] + H * (.2 + .04 * math.sin(3 * math.atan2(co.y - c[1], co.x - c[0]) + seed)) else 0.)
    return c[2] + H * .86, Rm * .7


def planter_box(P, R, c, L=.6, W=.2, H=.17):
    """Long box of weathered planks: two side boards, two end boards, a bottom, corner pegs; soil inside."""
    x, y, z = c; t = .02
    for sy in (-1, 1):
        rbox('Box_Side', (x, y + sy * (W / 2 - t / 2), z + H / 2), (L, t, H), P['box'], r=.004, amp=.0015, chips=2, seed=R.randrange(99), div=.04, group='Main')
    for sx in (-1, 1):
        rbox('Box_End', (x + sx * (L / 2 - t / 2 - .012), y, z + H / 2 - .002), (t, W - 2 * t, H - .004), P['box'], r=.004, amp=.0015, chips=1, seed=R.randrange(99),
             div=.04, group='Main', grain='y')
        for sy in (-1, 1):
            rbox('Box_Peg', (x + sx * (L / 2 - .022), y + sy * (W / 2 + .001), z + H * (.3 + .4 * (sy > 0))), (.012, .004, .012), P['box'], r=.002, seed=2,
                 group='Main', detail=1)
    rbox('Box_Bottom', (x, y, z + .012), (L - .03, W - 2 * t, .02), P['box'], r=.003, seed=3, div=.06, group='Main')
    return z + H * .82, (L / 2 - t - .012, W / 2 - t)


def soil_top(P, R, c, r, z, rect=None):
    a = Acc()
    if rect:
        hx, hy = rect
        a.grid(lambda u, v: (c[0] - hx + 2 * hx * u, c[1] - hy + 2 * hy * v, z + .006 * nz((c[0] + u) * 9, (c[1] + v) * 9, 2.) + .008 * math.sin(math.pi * u) * math.sin(math.pi * v)), 12, 4)
    else:
        disc(a, (c[0], c[1], 0.), r, z, bump=.005, seed=R.uniform(0, 9), n=28, rings=3, dome=.008)
    a.build('Soil', P['soil'], group='Main', detail=0)


# ------------------------------------------------------------------ plants
def scallions(P, R, pts, s=1.):
    a, w = Acc(), Acc()
    for c in pts:
        c = Vector(c)
        w.tube([c - Vector((0, 0, .008)), c + Vector((0, 0, .03 * s)), c + Vector((0, 0, .055 * s))], [.017 * s, .016 * s, .012 * s], sides=7)
        for k in range(R.randint(9, 13)):
            ang = R.uniform(0, math.tau); lean = R.uniform(.02, .3); L = R.uniform(.18, .3) * s
            d = Vector((math.cos(ang), math.sin(ang), 0)); b0 = c + d * R.uniform(0, .008) + Vector((0, 0, .03 * s)); droop = R.uniform(0, .6) if R.random() < .3 else 0.
            pp = [b0 + d * (L * t * math.sin(lean + droop * t * t)) + Vector((0, 0, L * t * math.cos(lean + droop * t * t))) for t in [i / 5 for i in range(6)]]
            a.tube(pp, [.0045 * s, .0047 * s, .0042 * s, .0036 * s, .0026 * s, .0006], sides=4)
    a.build('Scallion_Leaf', P['scallion'], group='Main')
    w.build('Scallion_Base', P['scallion_w'], group='Main')


def herb(P, R, c, kind, r=.12, h=.26, n=None):
    """A bushy herb: stems from the soil branching up, opposite pairs of oval toothed leaves (perilla: large, purple below; mint: small)."""
    lv, st = Acc(), Acc(); c = Vector(c)
    big = kind == 'perilla'; n = n or (9 if big else 13)
    for k in range(n):
        a = k / n * math.tau + R.uniform(-.3, .3); rr = r * R.uniform(.15, .55); lean = R.uniform(.15, .55)
        d = Vector((math.cos(a), math.sin(a), 0)); hh = h * R.uniform(.7, 1.)
        base = c + d * rr * .3
        pts = [base + d * (rr * t + hh * t * math.sin(lean) * .5) + Vector((0, 0, hh * t)) for t in [i / 4 for i in range(5)]]
        st.tube(pts, [.004, .0036, .003, .0024, .0016], sides=4)
        for j in range(1, 5):
            p = pts[j]; Ll = (.085 if big else .04) * (1.15 - .15 * j) * R.uniform(.85, 1.1)
            for side in (-1, 1):
                ang = a + side * math.pi / 2 + j * .9 + R.uniform(-.2, .2); dd = Vector((math.cos(ang), math.sin(ang), 0))
                droop = R.uniform(-.1, .25)
                lv.leaf(lambda v, p=p, dd=dd, Ll=Ll, droop=droop: p + dd * (Ll * v) + Vector((0, 0, Ll * (.25 * v - droop * v * v))), Vector((-dd.y, dd.x, 0)),
                        lambda v, Ll=Ll, w=(.5 if big else .4): Ll * w * math.sin(math.pi * min(.05 + v, 1.) ** .8), nu=2, nv=4, cup=.3, ruffle=.002 if big else .001, seed=j)
        # a crown cluster at the top
        top = pts[-1]
        for side in range(3):
            ang = R.uniform(0, math.tau); dd = Vector((math.cos(ang), math.sin(ang), .6)).normalized(); Ll = (.045 if big else .025)
            lv.leaf(lambda v, p=top, dd=dd, Ll=Ll: p + dd * (Ll * v), Vector((-dd.y, dd.x, 0)), lambda v, Ll=Ll: Ll * .35 * math.sin(math.pi * min(.05 + v, 1.)), nu=2, nv=3, cup=.4)
    lv.build('Perilla' if big else 'Mint', P['perilla' if big else 'mint'], solid=.0015, group='Main')
    st.build('Herb_Stem', P['stem'], group='Main', detail=1)


def flowers(P, R, region, n=14, h=.13):
    """Small five-petalled flowers (white and pink) in bushy clumps: each clump a few short stems, each stem ending in two or three
    flowers, over a mound of leaves. region(R) -> a point on the soil."""
    lv, st, pw, pp, ey = Acc(), Acc(), Acc(), Acc(), Acc()
    for k in range(n):
        c = Vector(region(R)); pet = pw if R.random() < .5 else pp
        for j in range(6):   # the leaf mound
            a = R.uniform(0, math.tau); d = Vector((math.cos(a), math.sin(a), R.uniform(.1, .5))).normalized(); p = c + Vector((0, 0, h * R.uniform(.05, .3)))
            Ll = R.uniform(.035, .055)
            lv.leaf(lambda v, p=p, d=d, Ll=Ll: p + d * (Ll * v) - Vector((0, 0, .008 * v * v)), Vector((-d.y, d.x, 0)),
                    lambda v, Ll=Ll: Ll * .4 * math.sin(math.pi * min(.05 + v, 1.)), nu=2, nv=3, cup=.3)
        hh = h * R.uniform(.55, .85); lean = Vector((R.uniform(-.03, .03), R.uniform(-.03, .03), 0))
        top = c + Vector((0, 0, hh)) + lean
        st.tube([c, c + Vector((0, 0, hh * .5)) + lean * .4, top], [.0024, .0021, .0018], sides=3)
        for f in range(R.randint(2, 3)):
            q = top + Vector((R.uniform(-.025, .025), R.uniform(-.025, .025), R.uniform(-.015, .01)))
            if f: st.tube([top - Vector((0, 0, .01)), q], [.0016, .0014], sides=3)
            r = R.uniform(.015, .021)
            for i in range(5):
                a = i / 5 * math.tau + k + f
                d = Vector((math.cos(a), math.sin(a), .3)).normalized()
                pet.leaf(lambda v, q=q, d=d, r=r: q + d * (r * v), Vector((-d.y, d.x, 0)), lambda v, r=r: r * .45 * math.sin(math.pi * min(.15 + v * .9, 1.)) ** .6,
                         nu=2, nv=2, cup=.2)
            ey.tube([q - Vector((0, 0, .002)), q + Vector((0, 0, .004))], [.0045, .0035], sides=5)
    lv.build('Flower_Leaf', P['flower_leaf'], solid=.0012, group='Main')
    st.build('Flower_Stem', P['stem'], group='Main', detail=1)
    pw.build('Petal_White', P['petal_w'], solid=.001, group='Main')
    pp.build('Petal_Pink', P['petal_p'], solid=.001, group='Main')
    ey.build('Flower_Eye', P['flower_eye'], group='Main', detail=1)


def in_circle(c, r):
    def f(R):
        a = R.uniform(0, math.tau); rr = r * math.sqrt(R.random()); return (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2])
    return f


def in_rect(c, hx, hy):
    return lambda R: (c[0] + R.uniform(-hx, hx), c[1] + R.uniform(-hy, hy), c[2])


def weeds(P, R, c, r, z, n=3):
    for k in range(n):
        a = R.uniform(0, math.tau); rr = r * R.uniform(.3, .8)
        FP.grass_tuft('Pot_Weed', (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), z), R.randint(3, 5), R.uniform(.05, .1), P['grass'], R, lean=.45, detail=2, spread=.015)


# ------------------------------------------------------------------ the fifteen
def pot_with(P, R, c, pot, H, plant):
    if pot == 'terra': zs, ri = terracotta(P, R, c, H)
    elif pot == 'broken': zs, ri = terracotta(P, R, c, H, broken=True)
    else: zs, ri = glazed(P, R, c, H)
    soil_top(P, R, c, ri, zs)
    sc = H / .25
    q = (c[0], c[1], zs)
    if plant == 'scallion':
        scallions(P, R, [(q[0] + ri * .45 * math.cos(a), q[1] + ri * .45 * math.sin(a), zs) for a in (0., 2.1, 4.2)] + [q], s=min(1.2, .75 + .3 * sc))
    elif plant in ('perilla', 'mint'):
        herb(P, R, q, plant, r=ri, h=(.26 if plant == 'perilla' else .17) * min(1.25, .8 + .25 * sc))
    elif plant == 'flowers':
        flowers(P, R, in_circle(q, ri * .85), n=int(10 + 8 * sc), h=.12 * min(1.2, .8 + .25 * sc))
    elif plant == 'weeds':
        weeds(P, R, q, ri, zs, 4)
    return zs


def box_with(P, R, c, plant, L=.6):
    zs, (hx, hy) = planter_box(P, R, c, L=L)
    soil_top(P, R, c, 0, zs, rect=(hx, hy))
    q = (c[0], c[1], zs)
    if plant == 'flowers':
        flowers(P, R, in_rect(q, hx * .9, hy * .75), n=24)
    elif plant == 'scallion':
        scallions(P, R, [(c[0] + x, c[1] + R.uniform(-.02, .02), zs) for x in (-.21, -.1, 0., .11, .21)], s=.95)
    elif plant == 'herbs':
        herb(P, R, (c[0] - .14, c[1], zs), 'perilla', r=.08, h=.24, n=5); herb(P, R, (c[0] + .15, c[1], zs), 'mint', r=.08, h=.15, n=8)


def tub_with(P, R, c, plant):
    t = tub('Planter_Tub', c, .17, .24, P['tub'], P['hoop'], staves=16, flare=.1, seed=R.randrange(99))
    zs = c[2] + t['Hh'] * .84; ri = t['inner'](t['Hh'] * .84) - .004
    soil_top(P, R, c, ri, zs)
    q = (c[0], c[1], zs)
    if plant == 'perilla': herb(P, R, q, 'perilla', r=ri, h=.3)
    else: flowers(P, R, in_circle(q, ri * .85), n=22, h=.14)


VAR = {
    1: ('PotScallion', '素燒陶盆種蔥', ('pot', 'terra', .25, 'scallion')),
    2: ('GlazedPerilla', '釉陶盆種紫蘇', ('pot', 'glazed', .3, 'perilla')),
    3: ('BoxFlowers', '長木盒種小花', ('box', 'flowers')),
    4: ('PotScallionSmall', '小陶盆種蔥', ('pot', 'terra', .17, 'scallion')),
    5: ('PotMint', '大陶盆種薄荷', ('pot', 'terra', .32, 'mint')),
    6: ('PotFlowers', '陶盆種小花', ('pot', 'terra', .22, 'flowers')),
    7: ('GlazedFlowers', '釉陶盆種小花', ('pot', 'glazed', .26, 'flowers')),
    8: ('BoxScallion', '長木盒種蔥', ('box', 'scallion')),
    9: ('BoxHerbs', '長木盒種紫蘇和薄荷', ('box', 'herbs')),
    10: ('TubPerilla', '木盆種紫蘇', ('tub', 'perilla')),
    11: ('TubFlowers', '木盆種小花', ('tub', 'flowers')),
    12: ('PotEmpty', '空陶盆（只有土和雜草）', ('pot', 'terra', .3, 'weeds')),
    13: ('PotFallen', '倒在地上的空陶盆', ('fallen',)),
    14: ('SillTrio', '窗台三盆（蔥、薄荷、小花）', ('trio',)),
    15: ('GlazedScallion', '釉陶盆種蔥', ('pot', 'glazed', .26, 'scallion')),
}


def build_for(var):
    def build(P):
        V.clear(); R = random.Random(f'YP07_{var:02d}')
        spec = VAR[var][2]
        if spec[0] == 'pot': pot_with(P, R, (0., 0., 0.), spec[1], spec[2], spec[3])
        elif spec[0] == 'box': box_with(P, R, (0., 0., 0.), spec[1])
        elif spec[0] == 'tub': tub_with(P, R, (0., 0., 0.), spec[1])
        elif spec[0] == 'fallen':   # an empty pot knocked over on its side, a little soil spilled out of the mouth
            import bpy
            from mathutils import Matrix
            before = set(bpy.data.objects)
            H = .25; terracotta(P, R, (0., 0., 0.), H)
            Rt = H * .52 * 1.05
            M = Matrix.Translation((0., -.02, Rt * .93)) @ Matrix.Rotation(math.radians(84), 4, 'X') @ Matrix.Translation((0., 0., -H / 2))
            for o in set(bpy.data.objects) - before: o.matrix_world = M @ o.matrix_world
            a = Acc()
            a.grid(lambda u, v: (-.13 + .26 * u, -.17 - .16 * v, .003 + .025 * math.sin(math.pi * u) * (1 - v) ** 1.5 + .004 * nz(u * 7, v * 7, 1.)), 10, 6)
            a.build('Spilled_Soil', P['soil'], group='Main')
            weeds(P, R, (0., -.2, 0.), .08, 0., 2)
        else:   # three small pots on a short plank, the way they stand on a window sill
            rbox('Sill_Plank', (0., 0., .011), (.62, .17, .022), P['plank'], r=.004, amp=.001, chips=1, seed=5, div=.05, group='Main')
            pot_with(P, R, (-.2, 0., .022), 'terra', .15, 'scallion'); pot_with(P, R, (0., 0., .022), 'terra', .16, 'mint')
            pot_with(P, R, (.2, 0., .022), 'terra', .15, 'flowers')
        S['prop'] = dict(kind='yp07')
    return build


def checks(aid, check, cfg):
    import ti_pipeline as pl
    lo, hi = pl.eval_bounds([o for g, o in S['lods'][0].items()])
    d = hi - lo; m = max(d.x, d.y, d.z)
    hi_ = .75 if aid.startswith('YP07_14') else .66      # the sill trio: three 0.15 m pots on a 0.62 m plank, leaves hanging past its ends
    check('size_0p3_to_0p6', .28 <= m <= hi_, {'size_m': [round(v, 3) for v in d], 'largest_m': round(m, 3), 'design_m': [.3, .6],
          'note': 'pack: 0.3-0.6 m per pot; YP07_14 is three small pots on one plank (up to 0.75 m)' if hi_ > .7 else ''})
    return {'largest_m': round(m, 3)}


NOTE_HEAD = '盆栽（{zh}；三視圖 YP07-cand-4）：'
NOTE_BODY = {
    'terra': '素燒紅陶盆（厚捲口、口沿有缺角和苔）',
    'glazed': '深褐釉陶盆（圓肚、短頸，釉到下半截一條不規則的線，底部露胎）',
    'broken': '素燒紅陶盆，口沿缺了一大塊',
    'box': '風化木板釘成的長木盒（0.6 × 0.2 m）',
    'tub': '木片拼成、兩道竹箍的木盆（直徑 0.34 m）',
    'scallion': '種一叢叢蔥',
    'perilla': '種紫蘇（大葉、葉背帶紫）',
    'mint': '種薄荷（小葉）',
    'flowers': '種白色和粉紅色的五瓣小花',
    'herbs': '一頭紫蘇一頭薄荷',
    'weeds': '只有土和幾叢雜草',
    'fallen': '',
}


def note(var):
    name, zh, spec = VAR[var]
    if spec[0] == 'trio': return NOTE_HEAD.format(zh=zh) + '一片短木板上三個小素燒陶盆：蔥、薄荷、小花；放窗台用。'
    if spec[0] == 'fallen': return NOTE_HEAD.format(zh=zh) + '一個空的素燒陶盆（高 0.25 m）側倒在地上，盆口灑出一小片土，長了兩叢雜草。'
    pot = spec[1] if spec[0] == 'pot' else spec[0]; plant = spec[-1]
    size = f'，高 {spec[2]:.2f} m' if spec[0] == 'pot' else ''
    return NOTE_HEAD.format(zh=zh) + NOTE_BODY[pot] + size + '，' + NOTE_BODY[plant] + '；土面看得到。'


def register(ASSETS):
    common = dict(kind='yp07', palette=palette, tex=1024, ver='v001', ref='YP07/YP07-cand-4', slot='A1_QingxiVillage_PottedPlant', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin='footprint centre, z = 0 on the sill / ground', no_collision=True,
                  based_on='three-view YP07 (cand-4) and concept 2; clay, wood, bamboo and soil materials from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp07.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh, spec) in VAR.items():
        box = {13: ((-.3, -.38, 0.), (.3, .3, .45)), 14: ((-.44, -.25, 0.), (.44, .25, .66))}.get(var, ((-.36, -.25, 0.), (.36, .25, .66)))
        ASSETS[f'YP07_{var:02d}_{name}'] = dict(common, zh='盆栽：' + zh, build=build_for(var), box=box, limit=tuple(b - a for a, b in zip(*box)), note=note(var))
