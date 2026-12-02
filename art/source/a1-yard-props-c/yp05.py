"""YP05 wooden bench, long and short (C's 11/28 A1 pack, batch C; concept 3), on Josh's village-houses-b kit.

Work pack: 1.2 / 1.8 m; the seat worn to a polish, the legs tenoned. Three-view: art/references/YP05/ (cand-2).
One thick slab seat; two pairs of square legs splayed out both along and across the bench, each leg's tenon running right through
the seat and showing on top with a wedge split across it; a short stretcher between the legs of each pair and one long stretcher
along the middle, tenoned through the short ones. Seat top lighter and polished where people sit (lower roughness, rubbed edges).
Origin: footprint centre, z = 0 on the ground; long axis X, -Y is the front.
"""
import math, random
from mathutils import Vector
from ti_core import S, cyl, sphere, lathe, socket
from cr_parts import rbox, between, xlash, lash, rope, set_attr_list
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
import vh_wood as vw
import vh_court as vc

H = .45                      # seat top
ST = .085                    # seat thickness
LEG = (.066, .078)           # leg section (across x, across y)
SPLAY_X, SPLAY_Y = .05, .035 # how far each foot sits outside its top
V = {}


def palette():
    P = {}
    P['seat'] = vw.old_wood('Bench_Seat', (.085, .028, .009), (.36, .13, .04), weather=(.3, .15, .065), grey=.04, ground_h=0., checks=.8, wear=.75, sheen=.35)
    P['seat_old'] = vw.old_wood('Bench_Seat_Old', (.075, .045, .026), (.25, .155, .085), weather=(.2, .17, .13), grey=.4, ground_h=0., checks=1.5, wear=.8, sheen=.3)
    P['leg'] = vw.old_wood('Bench_Leg', (.065, .022, .008), (.28, .1, .032), weather=(.24, .12, .055), grey=.05, ground_h=.12, checks=.8, wear=.5)
    P['leg_old'] = vw.old_wood('Bench_Leg_Old', (.055, .034, .02), (.19, .12, .07), weather=(.17, .15, .12), grey=.45, ground_h=.16, checks=1.3, wear=.55)
    P['new'] = vw.old_wood('Bench_New_Wood', (.13, .085, .045), (.33, .23, .13), weather=(.22, .2, .16), grey=.1, ground_h=.08, checks=.3, wear=.35)
    P['wedge'] = vw.old_wood('Bench_Wedge', (.035, .022, .013), (.09, .055, .03), grey=.1, ground_h=0.)
    P['tenon'] = vw.old_wood('Bench_Tenon', (.045, .018, .007), (.17, .07, .025), grey=.05, ground_h=0., wear=.6, sheen=.2)
    P['twine'] = mm.hemp('Hemp_Twine', (.2, .14, .065), twist=220.0)
    P['moss'] = cm.moss_tuft('Foot_Moss', soft=True)
    P['grass'] = cm.weed_leaf('Foot_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    P['weave_tray'] = mm.weave('Tray_Weave', (.41, .3, .145), (.105, .072, .036), reed=.012, block=.036, green_cast=.18, wobble=.006, strip_var=.42)
    P['weave_basket'] = mm.weave('Basket_Weave', (.34, .24, .115), (.13, .088, .042), reed=.016, block=.03, plain=True, green_cast=.04, wobble=.004)
    P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.09, .085, .05), straw=(.3, .24, .14))
    P['chilli'] = tm.plain('Dried_Chilli', (.42, .035, .016), rough=.38, noise=.45, scale=30.)
    P['cloth'] = cm.canvas('Folded_Cloth', base=(.2, .22, .26), stain=(.09, .08, .07), faded=.5)
    P['straw'] = tm.straw('Hat_Straw', (.36, .27, .13), (.15, .1, .045))
    P['veg'] = tm.plain('Radish', (.6, .58, .5), rough=.45, noise=.3, scale=20.)
    P['veg_leaf'] = cm.weed_leaf('Radish_Leaf', (.04, .09, .02), (.08, .17, .04), (.12, .22, .05))
    return P


# ------------------------------------------------------------------ the bench
def bench(P, R, L, old=False, mend=False, crack=False, two=False):
    W = .3 if L > 1.5 else .28
    inset = .17 if L > 1.5 else .13
    seat_m = P['seat_old'] if old else P['seat']; leg_m = P['leg_old'] if old else P['leg']
    zt = H - ST / 2
    def sag(q, L=L):                             # a slight dip in the middle where people sit, the ends a hair proud
        t = q.x / (L / 2); q.z -= .004 * (1 - t * t) * (q.z > 0)
    if two:                                      # two planks side by side, a 6 mm gap
        for k, sy in enumerate((-1, 1)):
            rbox(f'Seat_Plank_{k}', (R.uniform(-.006, .006), sy * (W / 4 + .002), zt), (L + R.uniform(-.02, .01), W / 2 - .006, ST), seat_m, r=.013, amp=.002, freq=4.,
                 chips=2, seed=R.randrange(999), div=.05, warp=sag, group='Main')
    else:
        rbox('Seat', (0., 0., zt), (L, W, ST), seat_m, r=.016, amp=.0025, freq=4., chips=3 if old else 1, seed=R.randrange(999), div=.05, warp=sag, group='Main')
    if crack:                                    # a split run in from one end, held by two butterfly keys inlaid across it
        x0 = L / 2 - .32
        rbox('Seat_Crack', (x0 + .16, -.02, H - .002), (.34, .004, .012), P['wedge'], r=.001, seed=3, group='Main', detail=1)
        for k, x in enumerate((x0 + .06, x0 + .22)):
            from ti_core import extrude_profile
            bw = .05; pts = [(-bw / 2, -.022), (bw / 2, -.022), (bw * .2, 0.), (bw / 2, .022), (-bw / 2, .022), (-bw * .2, 0.)]
            extrude_profile('Seat_Key', [(px, py) for px, py in pts], .006, P['new'], plane='xy', p=(x, -.02, H - .0015), rot=(0, 0, math.pi / 2),
                            group='Main', detail=1)
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = Vector((sx * (L / 2 - inset), sy * (W / 2 - .06), H - ST))
            foot = Vector((top.x + sx * SPLAY_X, top.y + sy * SPLAY_Y, 0.))
            m = P['new'] if (mend and sx > 0 and sy < 0) else leg_m
            a = foot; b = top + (top - foot).normalized() * .012                      # the leg shoulders 1.2 cm into the seat underside
            between(f'Leg_{"LR"[sx > 0]}{"FB"[sy > 0]}', tuple(a), tuple(b), LEG[0], LEG[1], m, r=.009, amp=.0015, chips=2 if old else 1,
                    seed=R.randrange(999), div=.05, group='Main', flat='')
            # its tenon runs on up through the seat and stands 1 cm proud of the top (rounded by hands), darker end grain, a wedge driven across it
            tx, ty = top.x + sx * SPLAY_X * ST / (H - ST) * .5, top.y + sy * SPLAY_Y * ST / (H - ST) * .5
            rbox('Tenon', (tx, ty, H - ST / 2 + .005), (LEG[0] * .62, LEG[1] * .7, ST + .01), P['tenon'], r=.0045, amp=.001, seed=R.randrange(99),
                 group='Main', grain='z')
            rbox('Tenon_Wedge', (tx, ty, H + .0105), (.007, LEG[1] * .72, .003), P['wedge'], r=.0012, seed=R.randrange(99), group='Main', detail=1)
            legs.append((sx, sy, foot, top))
    # stretchers: across each leg pair low down, and one long one along the middle tenoned through the cross ones
    zs, zl = .13, .15
    for sx in (-1, 1):
        f = [l for l in legs if l[0] == sx]
        p = [(l[2] + (l[3] - l[2]) * (zs / (H - ST))) for l in f]
        a = p[0] + (p[0] - p[1]).normalized() * .02; b = p[1] + (p[1] - p[0]).normalized() * .02
        between(f'Stretcher_End_{sx}', tuple(a), tuple(b), .04, .045, leg_m, r=.007, amp=.0015, chips=1, seed=R.randrange(999), div=.05, group='Main')
    xe = L / 2 - inset + SPLAY_X * (1 - zs / (H - ST)) + .025
    between('Stretcher_Long', (-xe, 0., zl), (xe, 0., zl + R.uniform(-.004, .004)), .035, .045, leg_m, r=.007, amp=.0015, chips=1, seed=R.randrange(999), div=.06, group='Main')
    if mend:   # the cracked long stretcher bound with hemp at its middle
        xlash('Stretcher_Lash', (.08, 0., zl), (1, 0, 0), .028, (0, 0, 1), .028, .0035, P['twine'], seg=4, step=.02)
        lash('Stretcher_Bind', (.05, 0., zl), (1, 0, 0), .027, .06, .0035, P['twine'], turns=7, seg=4, step=.02)
    # a little moss and grass at the feet of the old ones
    for sx, sy, foot, top in legs:
        if old:
            FP.moss_patch('Foot_Moss', (foot.x - sx * LEG[0] / 2 - .002 * sx, foot.y, .04), (sx, 0, 0), .03, P['moss'], seed=R.randrange(99), detail=1)
        if old or R.random() < .4:
            FP.grass_tuft('Foot_Grass', (foot.x + sx * .04, foot.y + sy * .03, .0), R.randint(3, 5), R.uniform(.06, .12), P['grass'], R, lean=.4, detail=2, spread=.02)
    V['W'] = W; V['L'] = L
    return legs


# ------------------------------------------------------------------ things left on it
def chilli_tray(P, R, x):
    from ti_core import xf, T
    z = H + .002
    with xf(T(x, 0., z)):
        o = lathe('Bamboo_Tray', [(0., 0.), (.2, 0.), (.21, .01), (.215, .03), (.205, .03), (.198, .012), (0., .012)], (0., 0., 0.), P['weave_tray'], seg=40,
                  group='Main', detail=1)
    set_attr_list(o, 'wuv', [((v.co.x + v.co.y) * .707, (v.co.y - v.co.x) * .707, 0.) if math.hypot(v.co.x, v.co.y) < .197 else
                             (math.atan2(v.co.y, v.co.x) * .21, v.co.z + .2, 0.) for v in o.data.vertices])
    from ti_core import tube, torus
    torus('Bamboo_Tray_Hoop', (x, 0., z + .029), .208, .007, P['hoop'], major=48, minor=6, group='Main', detail=1)
    n = 0
    for k in range(400):
        if n >= 34: break
        r = .17 * math.sqrt(R.random()); a = R.uniform(0, math.tau); c = Vector((x + r * math.cos(a), r * math.sin(a), z + .02))
        yaw = R.uniform(0, math.tau); d = Vector((math.cos(yaw), math.sin(yaw), 0)); Lc = R.uniform(.07, .1)
        e0, e1 = c - d * Lc / 2, c + d * Lc / 2
        if max((e0 - Vector((x, 0, e0.z))).length, (e1 - Vector((x, 0, e1.z))).length) > .19: continue
        c.z += .012 * (n // 20)
        tube('Chilli', [tuple(e0 + Vector((0, 0, .012 * (n // 20)))), tuple(c), tuple(e1 + Vector((0, 0, .012 * (n // 20) - .003)))], .0095, P['chilli'],
             radii=[1., .85, .22], res=6, group='Main', detail=1)
        n += 1


def basket(P, R, x):
    vc.bamboo_basket(P, 'Bench_Basket', (x, 0., H + .001), s=.8)
    from ti_core import sphere, tube
    for k in range(5):   # white radishes with their leaves, heaped in it
        a = R.uniform(0, math.tau); r = R.uniform(0, .08); c = Vector((x + r * math.cos(a), r * math.sin(a), H + .16 + R.uniform(0, .03)))
        d = Vector((math.cos(a + 1.3), math.sin(a + 1.3), R.uniform(-.2, .3))).normalized(); Lr = R.uniform(.16, .2)
        tube('Radish', [tuple(c - d * Lr / 2), tuple(c), tuple(c + d * Lr / 2)], .024, P['veg'], radii=[.9, 1., .3], res=8, group='Main', detail=1)
        top = c - d * Lr / 2
        for j in range(3):
            from ti_core import leaf_petal
            dd = (-d + Vector((R.uniform(-.5, .5), R.uniform(-.5, .5), .6))).normalized()
            leaf_petal('Radish_Leaf', tuple(top), tuple(top + dd * R.uniform(.12, .17)), .025, P['veg_leaf'], lift=.3, group='Main', detail=1)


def hat_and_cloth(P, R, x):
    """A conical straw hat lying on the seat, and a folded blue cloth beside it."""
    lathe('Straw_Hat', [(0., .12), (.03, .11), (.2, .02), (.22, .006), (.215, 0.), (.2, .012), (.03, .1), (0., .108)][::-1], (x, .0, H + .004), P['straw'],
          seg=40, group='Main', detail=1)
    rbox('Folded_Cloth', (x - .34, .01, H + .018), (.26, .2, .034), P['cloth'], r=.012, amp=.003, freq=9., seed=5, div=.03, group='Main', detail=1)
    rbox('Folded_Cloth_Top', (x - .345, .005, H + .042), (.24, .18, .016), P['cloth'], r=.007, amp=.002, freq=9., seed=6, div=.03, group='Main', detail=1)


# ------------------------------------------------------------------ build
VAR = {
    1: ('BenchLong', '長凳（照三視圖）', 1.8, {}, None),
    2: ('BenchShort', '短凳', 1.2, {}, None),
    3: ('BenchLongOld', '長凳（舊）', 1.8, {'old': True}, None),
    4: ('BenchShortOld', '短凳（舊）', 1.2, {'old': True}, None),
    5: ('BenchLongMended', '長凳（補過）', 1.8, {'mend': True}, None),
    6: ('BenchShortMended', '短凳（坐面裂、蝴蝶榫）', 1.2, {'crack': True, 'old': True}, None),
    7: ('BenchLongChilli', '長凳（曬辣椒）', 1.8, {}, 'tray'),
    8: ('BenchShortBasket', '短凳（放竹簍）', 1.2, {'old': True}, 'basket'),
    9: ('BenchLongHat', '長凳（斗笠和布）', 1.8, {'old': True}, 'hat'),
    10: ('BenchLongTwoPlank', '長凳（兩片坐板）', 1.8, {'two': True}, None),
}


def collision():
    Vv, F = [], []
    L, W = V['L'], V['W']
    FP.hull_loft(Vv, F, [[(-L / 2, -W / 2, z), (L / 2, -W / 2, z), (L / 2, W / 2, z), (-L / 2, W / 2, z)] for z in (H - ST, H)])
    xi = L / 2 - (.17 if L > 1.5 else .13)
    for sx in (-1, 1):
        FP.hull_loft(Vv, F, [[(sx * xi - .05, -W / 2, z), (sx * xi + .05 + .02 * (sx > 0), -W / 2, z), (sx * xi + .05, W / 2, z), (sx * xi - .05, W / 2, z)]
                             for z in (0., H - ST)])
    return Vv, F


def build_for(var):
    name, zh, L, kw, extra = VAR[var]
    def build(P):
        V.clear(); R = random.Random(f'YP05_{var:02d}')
        bench(P, R, L, **kw)
        if extra == 'tray': chilli_tray(P, R, .45)
        elif extra == 'basket': basket(P, R, .25)
        elif extra == 'hat': hat_and_cloth(P, R, .4)
        socket('Socket_Seat', (0., 0., H))
        S['collision_mesh'] = collision()
        S['prop'] = dict(kind='yp05')
    return build


def checks(aid, check, cfg):
    from vl_checks import _bvh
    objs = [o for g, o in S['lods'][0].items() if not g.startswith('Detail_')]
    cast = _bvh(objs)
    L = VAR[int(aid[5:7])][2]
    xs = (-L / 2 + .06, 0., L / 2 - .06) if int(aid[5:7]) not in (7, 8, 9) else (-L / 2 + .06,)
    tops = [cast((x, .1, 3.), (0, 0, -1)) for x in xs]
    tops = [round(h[0].z, 3) if h else None for h in tops]
    check('seat_top_0p45', all(t is not None and abs(t - H) < .015 for t in tops), {'seat_z_m': tops, 'design_m': H, 'probes_x_m': [round(x, 2) for x in xs]})
    return {'seat_top_m': H, 'length_m': L}


NOTE = ('木長凳（{zh}；三視圖 YP05-cand-2）：長 {L} m、坐面高 0.45 m。單塊厚坐板（{tw}），上面中間磨亮、略凹，邊緣磨圓；兩對方腳往外八字斜，'
        '腳的榫頭穿過坐板、頂上看得到榫頭和一道楔子；每對腳之間一根短橫撐，中間一根長橫撐穿過短橫撐。{ex}')
EX = {1: '', 2: '', 3: '舊一點：木色偏灰、乾裂多、腳下長苔和草。', 4: '舊一點：木色偏灰、乾裂多、腳下長苔和草。',
      5: '右前腳換過一支新木（顏色淺），長橫撐裂了用麻繩綁住。', 6: '舊；坐板一端裂開，嵌了兩個蝴蝶榫拉住。', 7: '一端放一個竹盤曬著乾辣椒。',
      8: '舊；放著一個竹簍，裡面是帶葉的白蘿蔔。', 9: '舊；放著一頂斗笠和一塊折好的藍布。', 10: '坐面是兩片並排的木板（中間 6 mm 縫）。'}


def register(ASSETS):
    common = dict(kind='yp05', palette=palette, tex=1024, ver='v001', ref='YP05/YP05-cand-2', slot='A1_QingxiVillage_Bench', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']},
                  origin='footprint centre, z = 0 on the ground; long axis X, -Y is the front',
                  based_on='three-view YP05 (cand-2) and concept 3; materials (vh_wood) and the woven props from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp05.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh, L, kw, extra) in VAR.items():
        hx = L / 2 + SPLAY_X + .06
        ASSETS[f'YP05_{var:02d}_{name}'] = dict(common, zh='木' + zh, build=build_for(var), box=((-hx, -.3, 0.), (hx, .3, .8)), limit=(2 * hx, .6, .8),
                                                 note=NOTE.format(zh=zh, L=L, tw='兩片' if kw.get('two') else '約 8.5 cm 厚', ex=EX[var]))
