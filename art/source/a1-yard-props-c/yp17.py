"""YP17 water dippers and wooden basins (C's 11/28 A1 pack, batch C; by the water jar and the well; concept 6), on Josh's kit.

Work pack: 0.2-0.6 m. Three-view: art/references/YP17/ (cand-1; the bamboo-handled dipper after cand-2): a large shallow staved basin
0.6 m across with two split-bamboo hoops and a little water in it, a smaller basin 0.35 m, a dipper made from half a dried bottle gourd
resting on the rim, a wooden dipper (a small staved cup with a bamboo handle).
Origin: footprint centre (of the main piece), z = 0 on the ground.
"""
import math, random
from mathutils import Vector
from ti_core import S, socket, cyl
from cr_parts import rbox, between, pole
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
import vh_wood as vw
from yc_common import Acc, tub, disc, cloth_heap, gourd_dipper, gourd_mat, bamboo_ladle, round_dipper, veg_leaf, stalk

V = {}


def palette():
    P = {}
    P['tub'] = vw.old_wood('Basin_Staves', (.2, .085, .032), (.56, .29, .12), weather=(.34, .19, .095), grey=.03, ground_h=.065, checks=.8, wear=.85, period=.022)
    P['tub_old'] = vw.old_wood('Basin_Staves_Old', (.05, .03, .016), (.23, .14, .075), weather=(.18, .16, .13), grey=.5, ground_h=.08, checks=1.8, wear=.8, period=.022)
    P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.2, .13, .04), straw=(.56, .38, .11))
    P['moss'] = cm.moss_tuft('Basin_Moss', soft=True)
    P['gourd'] = gourd_mat('Dried_Gourd')
    P['culm'] = cm.culm('Ladle_Bamboo', green=(.11, .095, .035), straw=(.34, .24, .095), mud_h=0.)
    P['water'] = tm.plain('Basin_Water', (.035, .045, .04), rough=.06, noise=.2, scale=5.)
    P['cloth'] = mm.cloth('Soaking_Cloth', (.06, .075, .1), dirt=.3, coarse=1.4)
    P['greens'] = veg_leaf('Bok_Choy_Leaf', (.5, .53, .4), (.14, .3, .05), (.08, .22, .03), rib=(.55, .58, .44), rib_w=.12, crinkle=.5, age=.1)
    P['radish'] = tm.plain('Radish', (.6, .58, .5), rough=.45, noise=.3, scale=20.)
    P['stool'] = vw.old_wood('Stool_Wood', (.07, .045, .026), (.22, .15, .085), weather=(.2, .17, .13), grey=.3, ground_h=.1, wear=.6, sheen=.2)
    P['stone'] = cm.stone('Prop_Stone', light=(.15, .14, .125), dark=(.06, .058, .05), ochre=(.17, .15, .11), moss=.7)
    P['grass'] = cm.weed_leaf('Foot_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    return P


def big(P, c=(0., 0., 0.), old=False, seed=1):
    t = tub('Basin_Large', c, .3, .31, P['tub_old'] if old else P['tub'], P['hoop'], staves=28, flare=.1, base=.022, seed=seed, band=.025)
    foot_moss(P, c, t, seed, 3); return t


def small(P, c=(0., 0., 0.), seed=2, H=.2, R0=.16, hoops=(.22, .74)):
    t = tub('Basin_Small', c, R0, H, P['tub'], P['hoop'], staves=16, flare=.08, base=.02, seed=seed, hoops=hoops)
    foot_moss(P, c, t, seed, 2); return t


def foot_moss(P, c, t, seed, n):
    """Olive moss in a few stave joints just above the damp foot."""
    for k in range(n):
        a = 1.9 + k * 2.3 + seed * .7; r = t['Rb'] + .003
        FP.moss_patch('Basin_Moss', (c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + .025), (math.cos(a), math.sin(a), 0), .045, P['moss'], seed=seed * 7 + k, detail=1)


def water(P, c, t, level):
    z = t['Hh'] * level; r = t['inner'](z) - .002
    a = Acc(); disc(a, (c[0], c[1], c[2] + z), r, 0., n=32, rings=3); a.build('Water', P['water'], group='Main', detail=1)


def greens(P, R, c, t):
    """Bok choy and two radishes floating / lying in the basin water."""
    a = Acc(); z = c[2] + t['Hh'] * .55
    for k in range(4):
        q = Vector((c[0] + R.uniform(-.1, .1), c[1] + R.uniform(-.1, .1), z + .01)); g0 = R.uniform(0, math.tau); yaw = R.uniform(0, math.tau)
        d0 = Vector((math.cos(yaw), math.sin(yaw), 0)); a.at(q)
        for j in range(6):
            a_ = yaw + (j - 2.5) * .22; d = Vector((math.cos(a_), math.sin(a_), 0)); sd = Vector((-d.y, d.x, 0))
            Ll = R.uniform(.15, .2)
            a.leaf(lambda v, q=q, d=d, Ll=Ll: q + d * (Ll * v) + Vector((0, 0, .015 * math.sin(math.pi * v) + .004 * j)), sd,
                   lambda v, Ll=Ll: Ll * (.12 + .25 * math.sin(math.pi * min(v * 1.1, 1.)) * (v > .3)), nu=3, nv=6, cup=.35, ruffle=.004, seed=j)
    a.build('Bok_Choy', P['greens'], solid=.002, group='Main', detail=1, back_w=.1, rim_w=.04, rows=True, seen_w=3.)
    for k in range(2):
        q = Vector((c[0] + R.uniform(-.08, .08), c[1] + R.uniform(-.08, .08), z + .02)); d = Vector((math.cos(k * 2.), math.sin(k * 2.), .1)).normalized()
        r_ = Acc(); r_.tube([q - d * .09, q, q + d * .09], [.022, .026, .006], sides=10); r_.build('Radish', P['radish'], group='Main', detail=1, rows=True)


def stool(P, R, h=.28):
    """A low washing stool: a thick plank on four splayed legs."""
    rbox('Stool_Top', (0., 0., h - .022), (.52, .34, .045), P['stool'], r=.01, amp=.002, chips=1, seed=4, div=.05, group='Main')
    for sx in (-1, 1):
        for sy in (-1, 1):
            between('Stool_Leg', (sx * .22, sy * .15, 0.), (sx * .18, sy * .11, h - .04), .045, .045, P['stool'], r=.006, seed=R.randrange(99), div=.05, group='Main')
    for sx in (-1, 1):
        between('Stool_Stretcher', (sx * .2, -.14, .1), (sx * .2, .14, .1), .03, .03, P['stool'], r=.005, seed=R.randrange(99), div=.05, group='Main')


def ears(P, t, c=(0., 0., 0.)):
    """Two stave ears standing up on opposite sides, a bamboo rod across them as the handle (a 'lifting basin')."""
    for sx in (-1, 1):
        x = c[0] + sx * (t['R0'] - .009)
        rbox('Basin_Ear', (x, c[1], c[2] + t['Hh'] + .045), (.022, .07, .1), P['tub'], r=.008, amp=.001, seed=7 + sx, div=.03, group='Main')
    pole('Basin_Handle', (c[0] - t['R0'] - .02, c[1], c[2] + t['Hh'] + .07), (c[0] + t['R0'] + .02, c[1], c[2] + t['Hh'] + .072), .012, .011, P['culm'],
         node_gap=.2, seed=4, seg=8, group='Main')


VAR = {
    1: ('GourdDipper', '葫蘆水瓢', .25),
    2: ('BambooLadle', '竹柄木勺', .45),
    3: ('BasinLarge', '大木盆', .62),
    4: ('BasinSmall', '小木盆', .36),
    5: ('BasinSet', '木盆組（照三視圖）', .92),
    6: ('BasinStack', '疊起來的木盆', .62),
    7: ('BasinGreens', '木盆洗菜', .62),
    8: ('BasinCloth', '木盆泡衣', .62),
    9: ('BasinHandled', '提耳木盆', .66),
    10: ('BasinDrying', '側放晾乾的木盆', .66),
    11: ('BasinSmallLadle', '小木盆加木勺', .6),
    12: ('BasinOnStool', '木盆放在矮凳上', .62),
}


def build_for(var):
    def build(P):
        V.clear(); R = random.Random(f'YP17_{var:02d}')
        col = None
        if var == 1:
            gourd_dipper('Gourd_Dipper', (-.06, 0., 0.), P['gourd'])
        elif var == 2:
            bamboo_ladle('Ladle', (-.17, 0., 0.), P['tub'], P['culm'], yaw=0.)
        elif var in (3, 6, 7, 8, 12):
            z0 = .28 if var == 12 else 0.
            if var == 12: stool(P, R)
            t = big(P, (0., 0., z0), old=var == 6)
            if var == 6:
                small(P, (0., 0., t['base']), seed=3, H=.15)
                tub('Basin_Mid', (0., 0., t['base'] + .02), .225, .17, P['tub_old'], P['hoop'], staves=18, base=.02, seed=4)
            elif var == 7:
                water(P, (0., 0., z0), t, .55); greens(P, R, (0., 0., z0), t)
            elif var == 8:
                water(P, (0., 0., z0), t, .6); cloth_heap('Soaking_Cloth', (.02, -.02, z0 + t['Hh'] * .45), .22, .1, P['cloth'], seed=4.)
            elif var == 12:
                water(P, (0., 0., z0), t, .5); gourd_dipper('Gourd_Dipper', (.05, .05, z0 + t['Hh'] * .5 + .01), P['gourd'], yaw=math.radians(20), pitch=math.radians(-14))
            col = (t['R0'], z0 + t['Hh'])
        elif var == 4:
            t = small(P); col = (t['R0'], t['Hh'])
        elif var == 5:   # the three-view: big basin with water, the gourd dipper across its rim, the small basin and the ladle beside it
            t = big(P, (-.2, 0., 0.)); water(P, (-.2, 0., 0.), t, .78)
            gourd_dipper('Gourd_Dipper', (-.33, .08, t['Hh'] - .07), P['gourd'], yaw=math.radians(18), pitch=math.radians(-16), tilt=math.radians(14), s=1.1)
            small(P, (.25, .06, 0.), seed=5, R0=.135, hoops=())
            round_dipper('Dipper', (.18, -.057, .2), P['tub'], P['culm'], yaw=math.radians(60), lean=math.radians(62), L=.42)   # on the small basin's rim
            col = (t['R0'], t['Hh'], -.2)
        elif var == 9:
            t = tub('Basin_Handled', (0., 0., 0.), .27, .24, P['tub'], P['hoop'], staves=20, flare=.08, seed=9); ears(P, t)
            water(P, (0., 0., 0.), t, .5); col = (t['R0'], t['Hh'])
        elif var == 10:  # stood on edge to drain, leaning back on a stone
            from mathutils import Matrix
            import bpy
            before = set(bpy.data.objects)
            t = big(P, (0., 0., 0.), old=True, seed=6)
            M = Matrix.Translation((0., .02, .3)) @ Matrix.Rotation(math.radians(-72), 4, 'X') @ Matrix.Translation((0., 0., -.1))
            for o in set(bpy.data.objects) - before:
                o.matrix_world = M @ o.matrix_world
            FP.pebble('Prop_Stone', (0., -.24, .05), .1, P['stone'], seed=3, flat=.6, group='Main')
            col = (.32, .64)
        elif var == 11:
            t = small(P); water(P, (0., 0., 0.), t, .5)
            bamboo_ladle('Ladle', (.0, .0, t['base'] + .004), P['tub'], P['culm'], yaw=math.radians(30))
            col = None
        for k in range(4 if var > 2 else 0):     # a few weeds right at the foot (inside the design footprint)
            a = R.uniform(0, math.tau); r = VAR[var][2] / 2 - .06 + R.uniform(0, .02)
            FP.grass_tuft('Foot_Grass', (r * math.cos(a), r * math.sin(a), 0.), R.randint(3, 5), R.uniform(.06, .12), P['grass'], R, lean=.15, detail=2, spread=.01)
        if col:
            Vv, F = [], []
            r, h, cx = (col + (0.,))[:3]
            FP.hull_loft(Vv, F, [[(cx + r * math.cos(a), r * math.sin(a), z) for a in [k * math.tau / 12 for k in range(12)]] for z in (0., h)])
            S['collision_mesh'] = (Vv, F)
        S['prop'] = dict(kind='yp17')
    return build


NOTES = {
    1: '葫蘆水瓢：一整顆曬乾的葫蘆，大肚子側面切開一個橢圓口當瓢（裡面是淡色的纖維、切口一圈淡綠白），葫蘆頸子直接當握柄、末端圓鈍；外皮光滑金黃。長約 0.29 m，放在地上時瓢肚和柄尾著地。',
    2: '竹柄木勺：一個小木筒（木片拼成、內有底）從筒壁靠口的地方插一支竹柄，長約 0.45 m。',
    3: '大木盆：直徑 0.6 m、高 0.31 m，木片拼成，兩道竹箍，上寬下窄，盆底濕深色。',
    4: '小木盆：直徑 0.32 m、高 0.2 m（高筒形）。',
    5: '木盆組（照三視圖 YP17-cand-1）：大木盆裝水，葫蘆瓢擱在盆沿；旁邊一個高筒小木盆，一支圓碗竹柄木勺碗口朝前、竹柄斜靠在小盆口沿上。',
    6: '三個木盆疊在一起（大、中、小），舊一點。',
    7: '大木盆裝水，泡著幾把小白菜和兩根白蘿蔔。',
    8: '大木盆裝水，泡著一團深藍色的衣服。',
    9: '提耳木盆：兩片木片高出盆口當耳朵，中間穿一根竹竿當提把；裝一半水。',
    10: '大木盆側立著晾乾，背後靠一塊石頭。',
    11: '小木盆裝水，竹柄木勺放在盆裡。',
    12: '大木盆放在一張矮木凳上（洗衣、洗菜的高度），盆裡有水，葫蘆瓢擱在盆裡。',
}


def checks(aid, check, cfg):
    import ti_pipeline as pl
    objs = [o for g, o in S['lods'][0].items()]
    lo, hi = pl.eval_bounds(objs)
    want = VAR[int(aid[5:7])][2]
    span = max(hi.x - lo.x, hi.y - lo.y)
    check('size_0p2_to_0p6_per_piece', abs(span - want) < .12, {'largest_horizontal_m': round(span, 3), 'design_m': want,
          'note': 'single pieces 0.2-0.6 m; the set and the stool add the pieces beside / under the basin'})
    return {'span_m': round(span, 3)}


def register(ASSETS):
    common = dict(kind='yp17', palette=palette, tex=1024, ver='v001', ref='YP17/YP17-cand-1', slot='A1_QingxiVillage_WaterBasins', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin='footprint centre, z = 0 on the ground',
                  based_on='three-view YP17 (cand-1; the bamboo dipper after cand-2) and concept 6; materials (vh_wood, mk_mats bamboo) from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp17.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh, span) in VAR.items():
        hb = {1: (.22, .12, .25), 2: (.3, .1, .2), 5: (.6, .5, .6), 10: (.4, .45, .7), 12: (.4, .4, .8)}.get(var, (.42, .42, .5))
        extra = {'no_collision': True} if var in (1, 2, 11) else {}
        ASSETS[f'YP17_{var:02d}_{name}'] = dict(common, zh=zh, build=build_for(var), box=((-hb[0], -hb[1], 0.), (hb[0], hb[1], hb[2])), limit=(2 * hb[0], 2 * hb[1], hb[2]),
                                                 note=NOTES[var], **extra)
