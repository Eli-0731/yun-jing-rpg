"""ST01 goods on the stalls (work pack 2026-11-28 B-150h batch C: 豆、米、乾辣椒竹盤、捆好的藥材、蔬菜; 0.2-0.6 m, 40 in all; concept 3).
The work pack: they must go into the BK01 baskets and onto the MS01 table; the herb bundles carry no writing.
Heaps (Beans_A-H, Rice_A-D): a heaped mound whose base circle is the inner rim of one named BK01 basket or tray (it sits on that piece's
  Socket_Goods); beans are rounded cells on the mound (baked) with loose beans on top in geometry, rice a fine grain.
Chilli trays (ChiliTray_A-D): a BK01-style woven tray with dried chillies (the YP08 chilli) spread on it to dry.
Herb bundles (Herb_A-J): dried stems with leaves, roots, rolled bark, flower heads or rushes, tied with hemp; plain, no labels.
Vegetables (Veg_*): napa cabbage, white radish, eggplant, pumpkin, bottle gourd, scallions, bamboo shoots, sweet potatoes.
Origin: bottom centre, z = 0 at the lowest point, front -Y. No collision (small goods on a table or in a basket).
"""
import math, random
from mathutils import Vector
import bpy
import vl_mats
import ti_mats as tm
import mk_mats as mm
from ti_core import S, mesh, torus
from vh_court import along
import bk_weave as BW
import bk_baskets as BKB
import yp_strings as YS
from yp_more import loft

HEAPS = {    # fits: the BK01 piece it fills; kind: bean colour or rice
    'Beans_A': dict(kind='red', fits='CarryBasket_A', h=.065, seed=101),
    'Beans_B': dict(kind='soy', fits='RoundBasket_A', h=.09, seed=102),
    'Beans_C': dict(kind='black', fits='CarryBasket_H', h=.06, seed=103),
    'Beans_D': dict(kind='mung', fits='CarryBasket_D', h=.05, seed=104),
    'Beans_E': dict(kind='red', fits='ShallowTray_B', h=.045, seed=105),
    'Beans_F': dict(kind='soy', fits='RoundBasket_H', h=.1, seed=106),
    'Beans_G': dict(kind='black', fits='ShallowTray_H', h=.04, seed=107),
    'Beans_H': dict(kind='broad', fits='CarryBasket_E', h=.06, seed=108),
    'Rice_A': dict(kind='rice', fits='RoundBasket_C', h=.08, seed=111),
    'Rice_B': dict(kind='brownrice', fits='RoundBasket_H', h=.09, seed=112),
    'Rice_C': dict(kind='rice', fits='CarryBasket_J', h=.06, seed=113),
    'Rice_D': dict(kind='rice', fits='ShallowTray_A', h=.05, seed=114),
}
BEAN = {   # colour, bean length, width (m), zh
    'red': ((.11, .02, .018), .007, .005, '紅豆'), 'soy': ((.5, .37, .16), .008, .0072, '黃豆'), 'black': ((.03, .028, .03), .009, .007, '黑豆'),
    'mung': ((.14, .2, .05), .005, .0042, '綠豆'), 'broad': ((.3, .2, .1), .02, .015, '蠶豆'),
    'rice': ((.62, .6, .52), .0055, .0025, '白米'), 'brownrice': ((.42, .3, .16), .0055, .0026, '糙米'),
}
TRAYS = {
    'ChiliTray_A': dict(rt=.25, H=.06, pitch=.018, age=.4, n=120, seed=121),
    'ChiliTray_B': dict(rt=.285, H=.065, pitch=.02, age=.6, n=150, seed=122),   # rim inside the 0.6 m limit
    'ChiliTray_C': dict(rt=.2, H=.05, pitch=.016, age=.3, n=80, seed=123),
    'ChiliTray_D': dict(rt=.28, H=.06, pitch=.019, age=.8, n=140, seed=124, mix=(.3, .3, .4)),
}
HERBS = {   # kind, length, girth, seed
    'Herb_A': dict(kind='leafy', L=.36, n=34, seed=131), 'Herb_B': dict(kind='leafy', L=.3, n=26, seed=132), 'Herb_C': dict(kind='leafy', L=.42, n=40, seed=133, grey=True),
    'Herb_D': dict(kind='root', L=.26, n=14, seed=134), 'Herb_E': dict(kind='root', L=.22, n=11, seed=135, pale=True),
    'Herb_F': dict(kind='bark', L=.28, n=10, seed=136), 'Herb_G': dict(kind='bark', L=.22, n=8, seed=137),
    'Herb_H': dict(kind='flower', L=.32, n=28, seed=138),
    'Herb_I': dict(kind='spike', L=.45, n=34, seed=139), 'Herb_J': dict(kind='spike', L=.36, n=26, seed=140, green=True),
}
VEG = {
    'Cabbage_A': dict(kind='cabbage', n=1, seed=151), 'Cabbage_B': dict(kind='cabbage', n=2, seed=152),
    'Radish_A': dict(kind='radish', n=3, seed=153), 'Radish_B': dict(kind='radish', n=4, seed=154),
    'Eggplant_A': dict(kind='eggplant', n=5, seed=155), 'Eggplant_B': dict(kind='eggplant', n=3, seed=156),
    'Pumpkin_A': dict(kind='pumpkin', n=1, seed=157), 'Pumpkin_B': dict(kind='pumpkin', n=1, seed=158, green=True),
    'Gourd_A': dict(kind='gourd', n=2, seed=159),
    'Scallion_A': dict(kind='scallion', n=16, seed=160), 'Scallion_B': dict(kind='scallion', n=11, seed=161),
    'BambooShoot_A': dict(kind='shoot', n=3, seed=162), 'BambooShoot_B': dict(kind='shoot', n=2, seed=163),
    'SweetPotato_A': dict(kind='sweetpotato', n=6, seed=164),
}
VEG_ZH = dict(cabbage='大白菜', radish='白蘿蔔', eggplant='茄子', pumpkin='南瓜', gourd='葫蘆', scallion='蔥', shoot='竹筍', sweetpotato='番薯')
HERB_ZH = dict(leafy='艾草一類帶葉的乾草藥', root='根類藥材（深褐、有縱皺和鬚根）', bark='捲起的樹皮', flower='帶花的乾菊花枝', spike='帶穗的乾草藥（益母草、穀精草一類）')


def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


# ------------------------------------------------------------------ materials
def grains_mat(name, base, cell, stretch=1., gloss=.4, var=.25):
    """A heap of beans or rice: rounded cells (one per grain), each its own tone, dark gaps between, bumped as domes."""
    m, g = tm._new(name, 'Main', False)
    P = g.geo('Position')
    Q = g.vmath('MULTIPLY', P, (1., 1., 1.))
    w = g.vmath('ADD', Q, g.vmath('MULTIPLY', g.vmath('SUBTRACT', g.noise(Q, 40., 2, .5, out='Color'), (.5, .5, .5)), (cell * .6, cell * .6, cell * .6)))
    edge = g.voronoi(g.vmath('MULTIPLY', w, (1., stretch, 1.)), 1. / cell, feature='DISTANCE_TO_EDGE')
    gap = g.maprange(edge, 0., .12, 1., 0.)
    pick = g.voronoi(g.vmath('MULTIPLY', w, (1., stretch, 1.)), 1. / cell, feature='F1', out='Color')
    sep = g.node('ShaderNodeSeparateXYZ'); g.link(pick, sep.inputs[0])
    col = g.ramp(sep.outputs['X'], [(.0, tuple(c * (1 - var) for c in base)), (.6, base), (1., tuple(min(1, c * (1 + var * .6)) for c in base))])
    col = g.mix(g.math('MULTIPLY', gap, .85), col, tuple(c * .2 for c in base))
    col = g.mul(1.0, col, g.ramp(g.ao(.012), [(0, (.45, .45, .45)), (1, (1, 1, 1))]))
    dome = g.maprange(edge, 0., .35, 0., 1.)
    tm._finish(g, col, g.math('ADD', gloss, g.math('MULTIPLY', gap, .35)), 0.0, g.bump(dome, .8, cell * .25))
    return m


def skin(name, base, rough=.5, noise=.3, scale=30., bump=.15, spots=None, gloss_coat=0.):
    """Vegetable skin: base colour with soft mottling, optional darker spots, a little bump."""
    m, g = tm._new(name, 'Main', False)
    P = g.geo('Position'); n = g.noise(P, scale, 4, .55)
    col = g.ramp(n, [(.3, tuple(c * (1 - noise) for c in base)), (.7, tuple(min(1, c * (1 + noise * .5)) for c in base))])
    if spots:
        sp = g.maprange(g.noise(P, spots[1], 3, .6), .6, .7)
        col = g.mix(sp, col, spots[0])
    col = g.mul(1.0, col, g.ramp(g.ao(.02), [(0, (.45, .45, .45)), (1, (1, 1, 1))]))
    tm._finish(g, col, g.math('ADD', rough, g.math('MULTIPLY', n, .1)), 0.0, g.bump(n, bump, .001), coat=gloss_coat)
    return m


def streak_mat(name, base, rough=.82, var=.38, bump=.7, scale=(5., 150., 150.)):
    """Dried root or stalk: fine lengthwise wrinkles (noise stretched along the bundle, x), darker in the creases."""
    m, g = tm._new(name, 'Main', False)
    P = g.geo('Position'); n = g.noise(g.vmath('MULTIPLY', P, scale), 1., 4, .62); n2 = g.noise(P, 35., 3, .5)
    t = g.math('ADD', g.math('MULTIPLY', n, .7), g.math('MULTIPLY', n2, .3))
    col = g.ramp(t, [(.28, tuple(c * (1 - var) for c in base)), (.5, base), (.72, tuple(min(1, c * (1 + var * .6)) for c in base))])
    col = g.mul(1.0, col, g.ramp(g.ao(.006), [(0, (.4, .4, .4)), (1, (1, 1, 1))]))
    tm._finish(g, col, rough, 0.0, g.bump(n, bump, .0007))
    return m


def gradient_mat(name, lo, hi, z0, z1, rough=.5, scale=40.):
    """Colour from lo at height z0 to hi at z1 (a napa cabbage: white stalks to pale green leaf tips), with veins."""
    m, g = tm._new(name, 'Main', False)
    P = g.geo('Position'); sep = g.node('ShaderNodeSeparateXYZ'); g.link(P, sep.inputs[0])
    t = g.maprange(sep.outputs['Z'], z0, z1)
    n = g.noise(P, scale, 3, .55)
    col = g.ramp(g.math('ADD', t, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .25)), [(.25, lo), (.75, hi)])
    vein = g.maprange(g.noise(g.vmath('MULTIPLY', P, (60., 60., 4.)), 1., 2, .5), .45, .55)
    col = g.mix(g.math('MULTIPLY', vein, .3), col, tuple(min(1, c * 1.2 + .03) for c in lo))
    col = g.mul(1.0, col, g.ramp(g.ao(.02), [(0, (.5, .5, .5)), (1, (1, 1, 1))]))
    tm._finish(g, col, rough, 0.0, g.bump(n, .2, .001))
    return m


def palette(aid):
    P = vl_mats.palette('diligent')
    P['twine'] = mm.hemp('String_Hemp', (.15, .11, .06), twist=220.0)
    P['straw'] = mm.hemp('Straw_Tie', (.34, .27, .13), twist=60.0)
    if aid in HEAPS:
        col, L, W, _ = BEAN[HEAPS[aid]['kind']]
        rice = HEAPS[aid]['kind'] in ('rice', 'brownrice')
        P['grain'] = grains_mat('Heap_Grains', col, cell=W * (1.1 if rice else .95), stretch=(L / W) if rice else 1., gloss=.55 if rice else .42, var=.18 if rice else .28)
        P['bean'] = skin('Loose_Bean', col, rough=.55 if rice else .3, noise=.25, scale=400., bump=.05)
    elif aid in TRAYS:
        V = TRAYS[aid]
        P.update(BKB.palette_age(V['age']))
        P['chili'] = [YS.chili_mat('Dried_Chili_Oxblood', (.115, .017, .007), .4, 'YP08a'), YS.chili_mat('Dried_Chili_Dark', (.078, .012, .005), .38, 'YP08b'),
                      YS.chili_mat('Dried_Chili_Brown', (.095, .027, .009), .46, 'YP08c')]
        P['calyx'] = tm.plain('Dried_Chili_Calyx', (.05, .036, .016), rough=.75, noise=.5, scale=120., bump=.3)
    elif aid in HERBS:
        V = HERBS[aid]
        P['stem'] = streak_mat('Herb_Stem', (.11, .085, .04) if V['kind'] != 'spike' else ((.13, .14, .05) if V.get('green') else (.22, .17, .07)), var=.3, bump=.3)
        P['spike'] = streak_mat('Herb_Spike', (.2, .14, .05) if not V.get('green') else (.15, .14, .05), var=.4, bump=.9, scale=(60., 60., 60.))
        P['petal'] = skin('Herb_Petal', (.4, .28, .08), rough=.85, noise=.25, scale=300., bump=.2)
        P['disc'] = skin('Herb_Disc', (.22, .14, .04), rough=.9, noise=.35, scale=500., bump=.6)
        P['leaf'] = skin('Herb_Leaf', (.075, .085, .04) if not V.get('grey') else (.12, .125, .095), rough=.8, noise=.35, scale=90., bump=.25)
        P['root'] = streak_mat('Herb_Root', (.12, .07, .036) if not V.get('pale') else (.3, .22, .11))
        P['bark'] = skin('Herb_Bark', (.22, .09, .045), rough=.75, noise=.35, scale=90., bump=.4)
        P['flower'] = skin('Herb_Flower', (.4, .26, .045), rough=.85, noise=.3, scale=200., bump=.35)
    else:
        V = VEG[aid]; k = V['kind']
        if k == 'cabbage':
            P['leaf'] = gradient_mat('Cabbage_Leaf', (.5, .52, .4), (.12, .24, .05), .1, .27)
        elif k == 'radish':
            P['root'] = skin('Radish_Skin', (.6, .6, .55), rough=.45, noise=.12, scale=40., bump=.1)
            P['top'] = skin('Radish_Leaf', (.08, .16, .035), rough=.7, noise=.3, scale=60., bump=.2)
        elif k == 'eggplant':
            P['skin'] = skin('Eggplant_Skin', (.028, .006, .028), rough=.22, noise=.25, scale=25., bump=.05, gloss_coat=.3)
            P['cap'] = skin('Eggplant_Cap', (.06, .09, .03), rough=.7, noise=.3, scale=80., bump=.3)
        elif k == 'pumpkin':
            base = (.3, .1, .018) if not V.get('green') else (.05, .075, .025)
            P['skin'] = skin('Pumpkin_Skin', base, rough=.55, noise=.35, scale=12., bump=.2, spots=((.5, .32, .1) if V.get('green') else (.3, .12, .03), 9.))
            P['cap'] = skin('Pumpkin_Stem', (.2, .17, .08), rough=.8, noise=.4, scale=60., bump=.5)
        elif k == 'gourd':
            P['skin'] = skin('Gourd_Skin', (.2, .26, .075), rough=.42, noise=.18, scale=15., bump=.06, spots=((.27, .32, .11), 18.))
            P['cap'] = skin('Gourd_Stem', (.2, .17, .08), rough=.8, noise=.4, scale=60., bump=.5)
        elif k == 'scallion':
            P['white'] = skin('Scallion_White', (.6, .6, .52), rough=.4, noise=.1, scale=60., bump=.05)
            P['green'] = skin('Scallion_Green', (.04, .11, .022), rough=.42, noise=.25, scale=40., bump=.05)
            P['green2'] = skin('Scallion_Green_Pale', (.08, .17, .04), rough=.45, noise=.2, scale=40., bump=.05)
            P['root'] = skin('Scallion_Root', (.4, .34, .24), rough=.9, noise=.3, scale=200., bump=.3)
        elif k == 'shoot':
            P['sheath'] = skin('Shoot_Sheath', (.32, .22, .09), rough=.7, noise=.3, scale=60., bump=.3, spots=((.1, .06, .03), 45.))
            P['tip'] = skin('Shoot_Tip', (.3, .3, .1), rough=.6, noise=.3, scale=60., bump=.2)
        elif k == 'sweetpotato':
            P['skin'] = skin('SweetPotato_Skin', (.2, .055, .06), rough=.6, noise=.3, scale=30., bump=.35, spots=((.12, .05, .04), 25.))
    return P


# ------------------------------------------------------------------ helpers
def settle():
    """Lowest point onto z = 0."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); zmin = 1e9
    for o in S['parts']:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        zmin = min([zmin] + [(e.matrix_world @ vv.co).z for vv in me.vertices]); e.to_mesh_clear()
    for o in S['parts']: o.location.z -= zmin
    for e in S['sockets'].values(): e.location.z -= zmin


def ellipsoids(name, items, mat, seg=6, ring=4, **kw):
    """Many small ellipsoids in one mesh: items = (centre, axis_long, length, width, height)."""
    V, F = [], []
    for c, a, L, W, H in items:
        a = Vector(a).normalized(); up = Vector((0, 0, 1)); b = up.cross(a); b = b.normalized() if b.length > 1e-6 else Vector((0, 1, 0)); u = a.cross(b)
        base = len(V)
        V.append(tuple(c - a * L / 2))
        for j in range(1, ring):
            ph = math.pi * j / ring; ca, sa = math.cos(ph), math.sin(ph)
            for i in range(seg):
                th = math.tau * i / seg
                V.append(tuple(c - a * (L / 2) * ca + (b * math.cos(th) * W / 2 + u * math.sin(th) * H / 2) * sa))
        V.append(tuple(c + a * L / 2)); top = len(V) - 1
        for i in range(seg): F.append((base, base + 1 + (i + 1) % seg, base + 1 + i))
        for j in range(ring - 2):
            r0 = base + 1 + j * seg; r1 = r0 + seg
            for i in range(seg): F.append((r0 + i, r0 + (i + 1) % seg, r1 + (i + 1) % seg, r1 + i))
        r0 = base + 1 + (ring - 2) * seg
        for i in range(seg): F.append((r0 + i, r0 + (i + 1) % seg, top))
    return mesh(name, V, F, mat, smooth=True, **kw)


def fit_of(target):
    V = BKB.VARIANTS[target]
    if V['kind'] == 'tray': return V['rt'] - .02, V.get('ay', 1.), .02
    B = BKB.body_of(V); return B.radius(1.) - .012, V.get('ay', 1.), None


# ------------------------------------------------------------------ heaps
def build_heap(P, aid):
    V = HEAPS[aid]; R = random.Random(V['seed'])
    r0, ay, _ = fit_of(V['fits']); h = V['h']
    col, L, W, zh = BEAN[V['kind']]
    rice = V['kind'] in ('rice', 'brownrice')
    lumps = [(R.uniform(0, math.tau), R.uniform(.2, .8), R.uniform(.004, .01)) for _ in range(7)]
    def zf(x, y):
        r = math.hypot(x, y / ay) / r0
        z = h * max(0., 1 - r * r) ** .75
        for a, rr, amp in lumps:
            z += amp * math.exp(-((x - rr * r0 * math.cos(a)) ** 2 + (y - rr * r0 * ay * math.sin(a)) ** 2) / (.004 + .2 * r0 * r0 * .1)) * max(0., 1 - r)
        return z
    nr, na = 14, 48; Vv, F = [], []
    for j in range(1, nr + 1):                 # rings 1..nr (ring nr is the rim at z = 0); a top point and a bottom point close it
        rr = j / nr
        for i in range(na):
            t = math.tau * i / na; x, y = r0 * rr * math.cos(t), r0 * ay * rr * math.sin(t)
            Vv.append((x, y, zf(x, y) if j < nr else 0.))
    for j in range(nr - 1):
        for i in range(na):
            a, b = j * na + i, j * na + (i + 1) % na
            F.append((a, a + na, b + na, b))
    Vv.append((0., 0., zf(0., 0.))); top = len(Vv) - 1
    Vv.append((0., 0., 0.)); bot = len(Vv) - 1
    last = (nr - 1) * na
    for i in range(na):
        F.append((i, (i + 1) % na, top))
        F.append((last + (i + 1) % na, last + i, bot))
    mesh('Heap_Mound', Vv, F, P['grain'], smooth=True, uvw=1.)
    # loose grains on top in geometry: the silhouette reads as beans, not a smooth dome
    n = int(min(1100 if not rice else 500, (r0 * r0 * ay * math.pi) / (L * W) * (.55 if not rice else .03)))   # beans: most of the top in real beans
    items = []
    for _ in range(n):
        rr = math.sqrt(R.random()) * .96; t = R.uniform(0, math.tau)
        x, y = r0 * rr * math.cos(t), r0 * ay * rr * math.sin(t)
        a = (math.cos(R.uniform(0, math.tau)), math.sin(R.uniform(0, math.tau)), R.uniform(-.3, .3))
        Hh = W * .9
        items.append((Vector((x, y, zf(x, y) + Hh * .25)), a, L, W, Hh))
    if items: ellipsoids('Heap_Loose', items, P['bean'], seg=5 if not rice else 4, ring=3, detail=1, uvw=.3)
    S['goods'] = dict(kind='heap', fit_r=r0, target='BK01_' + V['fits'], h=h, loose=n)
    settle()


# ------------------------------------------------------------------ chilli trays
def build_chili_tray(P, aid):
    V = dict(TRAYS[aid]); V['kind'] = 'tray'; R = random.Random(V['seed'])
    S['bk'] = dict(kind='tray')
    BKB.build_tray(P, aid, V, R)
    e = S['sockets'].pop('Socket_Goods', None)
    if e: bpy.data.objects.remove(e)
    rt, H = V['rt'], V['H']
    zf = lambda x, y: .014 + (H - .03) * min(1., math.hypot(x, y) / rt) ** 5
    mixw = V.get('mix', (.5, .3, .2))
    for k in range(V['n']):
        for _ in range(40):                    # the whole chilli on the tray (calyx end and tip inside the rim), not only where it starts
            rr = R.random() ** .65 * (rt - .075); t = R.uniform(0, math.tau)      # denser towards the middle: a heaped pile (concept 3)
            x, y = rr * math.cos(t), rr * math.sin(t)
            a = R.uniform(0, math.tau); d = Vector((math.cos(a), math.sin(a), R.uniform(-.03, .04)))
            L = R.uniform(.11, .15); rm = R.uniform(.0078, .0102)
            if math.hypot(x + d.x * L, y + d.y * L) < rt - .035: break
        mound = .042 * max(0., 1 - (rr / (rt - .06)) ** 2) * (k / V['n']) ** .7      # later ones lie higher up the pile
        base = Vector((x, y, zf(x, y) + rm * .95 + .0035 + mound))      # resting on the sheet, not through it - d.normalized() * L * .45
        bend = R.choice((Vector((-d.y, d.x, 0.)), Vector((d.y, -d.x, 0.))))     # dried chillies curl sideways as they lie, not up off the tray
        m = P['chili'][R.choices((0, 1, 2), mixw)[0]]
        YS.chili(f'Chili_{k}', base, d, L, rm, bend, m, R)
        YS.calyx(f'Chili_{k}_Calyx', base, d.normalized(), rm * .72, tuple(base - d.normalized() * .02 + Vector((0, 0, .004))), P)
    S['goods'] = dict(kind='chili_tray', chilies=V['n'])
    settle()


# ------------------------------------------------------------------ herb bundles (lying along x, tied in the middle)
def build_herb(P, aid):
    V = HERBS[aid]; R = random.Random(V['seed']); L = V['L']; k = V['kind']
    tie = R.uniform(-.04, .04); half = L / 2
    girth = {'leafy': .03, 'root': .034, 'bark': .03, 'flower': .028, 'spike': .024}[k]
    if k == 'bark':                            # quills are stiff: a straight bundle, packed side by side (2 cm quills) instead of pinched through one another
        rb = .0185 * math.sqrt(V['n'] / math.pi); girth = rb + .011    # neighbours just touch (tied tight)
    for i in range(V['n']):
        a = R.uniform(0, math.tau); rr = girth * math.sqrt(R.random())
        y0, z0 = rr * math.cos(a), girth + rr * math.sin(a) * .7
        if k == 'bark':
            a = i * 2.39996 + .3; rr = rb * math.sqrt((i + .5) / V['n']); y0, z0 = rr * math.cos(a), girth + rr * math.sin(a)
        fan = R.uniform(.6, 1.6)
        def at(x):                             # stems pinched at the tie, fanning out towards both ends
            f = min(1., abs(x - tie) / half)
            return Vector((x, y0 * (.35 + fan * f), girth + (z0 - girth) * (.35 + .65 * f) - (girth * .4 * f if z0 < girth else 0.)))
        x0 = -half + R.uniform(0, .04); x1 = half - R.uniform(0, .05)
        if k == 'root':                        # a dried tap root: crown at the thick end, ridged and wrinkled, kinked, side roots and fibres
            wob = [R.uniform(-1, 1) for _ in range(5)]
            pts = [at(x0 + (x1 - x0) * t) + Vector((0, .006 * math.sin(t * 6 + wob[0] * 3) + .004 * wob[1] * t * t, .003 * math.sin(t * 8 + wob[2] * 3)))
                   for t in [j / 22 for j in range(23)]]
            rr0 = R.uniform(.005, .0078); ph = R.uniform(0, 6.3)
            if R.random() < .5: pts = pts[::-1]
            prof = lambda t, r=rr0, w=wob: r * (1 - .82 * t) ** .75 * (1 + .1 * math.sin(t * 31 + w[3] * 4) + .06 * math.sin(t * 13 + w[4])) + .0009
            loft(f'Herb_Root_{i}', pts, prof, 12, P['root'], R, lobes=7, lobe_amp=.13, ph=ph, spin=i * 2.39996, grain='x', uvw=.8)
            d0 = (pts[0] - pts[1]).normalized()                  # the crown: a knobbly cap with the stub of the stem
            loft(f'Herb_Crown_{i}', [pts[0] + d0 * (.0025 * q) for q in range(4)], lambda t, r=rr0: r * (1.08 - .5 * t ** 2), 12, P['root'], R, lobes=5, lobe_amp=.2,
                 grain='x', detail=1, uvw=.4)
            for q in range(R.randint(1, 2)):                     # side roots
                j0 = R.randint(8, 16); p0 = pts[j0]; dd = (pts[j0 + 1] - pts[j0]).normalized()
                side = Vector((0, R.choice((-1, 1)), R.uniform(-.3, .3))); dd2 = (dd + side * .6).normalized()
                rp = [p0 + dd2 * (.045 * t) + side * (.004 * t * t) for t in [k_ / 6 for k_ in range(7)]]
                loft(f'Herb_Rootlet_{i}_{q}', rp, lambda t, r=rr0: r * .4 * (1 - .85 * t) + .0007, 7, P['root'], R, lobes=3, lobe_amp=.15, grain='x', detail=1, uvw=.4)
            fib = []
            for q in range(R.randint(4, 7)):                     # hair roots
                j0 = R.randint(10, 21); p0 = pts[j0]; dd = (pts[min(22, j0 + 1)] - pts[j0]).normalized()
                sd = Vector((0, R.uniform(-1, 1), R.uniform(-.5, .5))).normalized(); dd2 = (dd * .5 + sd).normalized(); Lf = R.uniform(.012, .03)
                fib.append([p0 + dd2 * (Lf * t) + dd * (.006 * t * t) for t in [k_ / 3 for k_ in range(4)]])
            for q, fp in enumerate(fib):
                loft(f'Herb_Fibre_{i}_{q}', fp, lambda t: .0007 * (1 - .6 * t) + .0002, 4, P['root'], R, grain='x', detail=2, uvw=.2)
        elif k == 'bark':                      # a quill of rolled bark: a curled sheet, open along one side, the ends showing the spiral
            r0 = R.uniform(.007, .01); turns = R.uniform(1.05, 1.5); ph = R.uniform(0, math.tau)
            x0, x1 = -half + R.uniform(0, .03), half - R.uniform(0, .03)
            na, nx = 18, 8; Vv, F = [], []
            for jx in range(nx + 1):
                x = x0 + (x1 - x0) * jx / nx; c = Vector((x, y0, z0))
                for ia in range(na + 1):
                    th = math.tau * turns * ia / na
                    rr = r0 * (1 - .4 * ia / na) * (1 + .03 * math.sin(jx * 1.7 + i))      # the inner turn well inside the outer (layers > 1 mm apart)
                    Vv.append((c.x, c.y + rr * math.cos(th + ph), c.z + rr * math.sin(th + ph)))
            for jx in range(nx):
                for ia in range(na):
                    a_ = jx * (na + 1) + ia; F.append((a_, a_ + 1, a_ + na + 2, a_ + na + 1))
            mesh(f'Herb_Bark_{i}', Vv, F, P['bark'], smooth=True, solid=.0013, grain='x', uvw=.8)
        else:
            if k in ('flower', 'spike'): x1 = half - R.uniform(0, .09)          # heads and spikes at different lengths, not a flat cut
            bend = R.uniform(-.012, .012); bz = R.uniform(-.004, .008)
            pts = [at(x0 + (x1 - x0) * t) + Vector((0, bend, bz)) * max(0., (x0 + (x1 - x0) * t - tie) / half) ** 2 for t in [j / 10 for j in range(11)]]
            r_s = .0016 if k != 'spike' else R.uniform(.0011, .002)
            loft(f'Herb_Stem_{i}', pts, lambda t, r=r_s: r * (1 - .3 * t), 5, P['stem'], R, spin=i * 2.39996, grain='x', uvw=.5)   # each turned by the golden angle
            if k in ('leafy', 'flower', 'spike'):
                nl = R.randint(5, 9) if k == 'leafy' else (R.randint(2, 4) if k == 'flower' else R.randint(0, 2))
                for j in range(nl):
                    x = R.uniform(x0 + .02, x1 - .02)
                    if abs(x - tie) < .03: continue
                    p = pts[min(10, max(0, int(round((x - x0) / (x1 - x0) * 10))))]
                    d = Vector((R.uniform(.3, 1.) * (1 if x > tie else -1), R.uniform(-1, 1), R.uniform(-.2, .6))).normalized()
                    n_ = 6; lp, ln = [], []; Lleaf = .04 if k != 'spike' else R.uniform(.07, .12); wl = .011 if k != 'spike' else .0035
                    for q in range(n_ + 1):
                        t = q / n_; lp.append(p + d * (Lleaf * t) + Vector((0, 0, -.3 * Lleaf * t * t))); ln.append(Vector((R.uniform(-.4, .4), R.uniform(-.4, .4), 1)).normalized() if q == 0 else ln[-1])
                    BW.ribbons(f'Herb_Leaf_{i}_{j}', [(lp, ln)], [[.0015 + wl * math.sin(math.pi * min(1., t * 1.3)) ** .8 * (1 - t) ** .3 for t in [q / n_ for q in range(n_ + 1)]]],
                               .001, P['leaf'] if k != 'spike' else P['stem'], R, detail=1, uvw=.4)
            tipd = (pts[-1] - pts[-2]).normalized()
            if k == 'flower':                  # a dried chrysanthemum head: a flat ring of narrow petals round a domed brown centre
                fd = (tipd + Vector((0, R.uniform(-.6, .6), R.uniform(.2, 1.)))).normalized()
                c = pts[-1] + fd * .002
                up = Vector((0, 0, 1)) if abs(fd.z) < .9 else Vector((1, 0, 0))
                b1 = fd.cross(up).normalized(); b2 = fd.cross(b1).normalized()
                loft(f'Herb_Disc_{i}', [c + fd * (.0018 * q) for q in range(4)], lambda t: .0055 * math.sin(math.pi * (.35 + .6 * t)) ** .6 + .0008, 14, P['disc'], R,
                     lobes=0, grain='x', uvw=.3)
                paths, ws = [], []
                npet = R.randint(15, 19); Lp = R.uniform(.008, .011)
                for q in range(npet):
                    th = math.tau * q / npet + R.uniform(-.1, .1); rd = b1 * math.cos(th) + b2 * math.sin(th)
                    curl = R.uniform(-.7, -.15)                       # dried: the petals shrivel and curl back
                    pp = [c + fd * .002 + rd * (.004 + Lp * t) + fd * (curl * Lp * t * t) for t in (0., .35, .7, 1.)]
                    paths.append((pp, [fd] * 4)); ws.append([.0018, .0022, .0018, .0008])
                BW.ribbons(f'Herb_Petals_{i}', paths, ws, .0007, P['petal'], R, detail=1, uvw=.3)
            if k == 'spike' and R.random() < .8:   # a seed spike: a tapering column of small bumps at the stem tip
                Ls = R.uniform(.035, .065); rs = R.uniform(.0035, .005)
                sp = [pts[-1] + tipd * (Ls * t) + Vector((0, 0, -.004 * t * t)) for t in [q / 8 for q in range(9)]]
                loft(f'Herb_Spike_{i}', sp, lambda t, r=rs: r * (.55 + .45 * math.sin(math.pi * min(1., .15 + t))) * (1 - .55 * t) + .0006
                     + .0008 * abs(math.sin(t * 40)), 10, P['spike'], R, lobes=8, lobe_amp=.22, grain='x', uvw=.5)
    rmax = {'leafy': .0016, 'root': .008, 'bark': .0105, 'flower': .0016, 'spike': .0022}[k]
    for s in range(4):
        torus('Herb_Tie', (tie - .012 + s * .008, 0., girth), (rb + .0105 + .0032) if k == 'bark' else girth * .36 + rmax + .0028, .0028, P['twine'], rot=(0, math.pi / 2, 0), major=18, minor=5, grain='x', uvw=.4)
    S['goods'] = dict(kind='herb', stems=V['n'])
    settle()


# ------------------------------------------------------------------ vegetables
def lathe_pts(n, x0, x1, y=0., z=0., d=Vector((1, 0, 0))):
    d = Vector(d).normalized(); return [Vector((0, y, z)) + d * (x0 + (x1 - x0) * k / n) for k in range(n + 1)]


def build_veg(P, aid):
    V = VEG[aid]; R = random.Random(V['seed']); k = V['kind']; n = V['n']
    if k == 'cabbage':
        for c in range(n):
            ox = (c - (n - 1) / 2) * .17; h = R.uniform(.28, .33); rr = R.uniform(.075, .09)
            core = [Vector((ox, 0, .012 + (h - .012) * q / 12)) for q in range(13)]
            loft(f'Cabbage_Core_{c}', core, lambda t, rr=rr: rr * .78 * (.8 + .2 * math.sin(math.pi * min(1, t * 1.4))) * (1 - .35 * t ** 4), 20, P['leaf'], R, grain='z', uvw=.9)
            for lf in range(8):                # leaves wrapped round the head, each a broad blade that curls in over the top
                th0 = R.uniform(0, math.tau); span = R.uniform(2.0, 2.8); out_ = .0034 * lf     # each leaf clear of the one inside it (leaves .0025 thick)
                ns, nh = 14, 14; Vv, F = [], []
                for j in range(nh + 1):
                    t = j / nh
                    for i in range(ns + 1):
                        u = i / ns - .5; a = th0 + span * u
                        tl = t * (1 - .18 * (2 * u) ** 2)                         # rounded leaf tip
                        rad = rr * (.8 + .2 * math.sin(math.pi * min(1., tl * 1.4)) ** .7) * (1 - .3 * tl ** 4) + out_
                        frill = .006 * math.sin(i * 2.3 + j * 1.7 + lf) * max(0., tl - .65) * 3
                        Vv.append((ox + (rad + frill) * math.cos(a), (rad + frill) * math.sin(a), h * tl * (.94 + .06 * lf / 8) + frill * .5 + .0014 * (7 - lf) * (1 - tl)))   # inner leaves stand a little up off the table
                for j in range(nh):
                    for i in range(ns):
                        a = j * (ns + 1) + i; F.append((a, a + 1, a + ns + 2, a + ns + 1))
                mesh(f'Cabbage_Leaf_{c}_{lf}', Vv, F, P['leaf'], smooth=True, solid=.0025, grain='z', uvw=.9)
    elif k == 'radish':
        for c in range(n):
            y = (c - (n - 1) / 2) * .07; L = R.uniform(.27, .32); rr = R.uniform(.03, .036)    # root and tops together inside the 0.62 m limit
            pts = lathe_pts(12, -L / 2, L / 2, y, rr, Vector((1, R.uniform(-.05, .05), 0)))
            loft(f'Radish_Root_{c}', pts, lambda t, rr=rr: rr * (.75 + .25 * math.sin(math.pi * min(1, t * 2.2))) * (1 - t) ** .55 + .002, 16, P['root'], R, grain='x', uvw=.9)
            for lf in range(5):                # leaf stalks from the shoulder, tied back along the root
                a = R.uniform(-.5, .5); p0 = Vector((-L / 2 + .005, y, rr))
                d = Vector((-1, math.sin(a) * .6, R.uniform(.1, .5))).normalized()
                lp = [p0 + d * (.15 * t) + Vector((0, 0, -.045 * t * t)) for t in [q / 8 for q in range(9)]]
                BW.ribbons(f'Radish_Leaf_{c}_{lf}', [(lp, [Vector((0, 0, 1))] * 9)], [[.006 + .03 * math.sin(math.pi * q / 8) ** .7 for q in range(9)]], .0012, P['top'], R, uvw=.5)
        for s in range(3):
            torus('Radish_Tie', (-.04 * 0 - .12 + s * .008, 0., .035), .05 + .01 * n / 4, .0028, P['straw'], rot=(0, math.pi / 2, 0), major=20, minor=5, grain='x', uvw=.4)
    elif k in ('eggplant', 'sweetpotato'):
        pile = [(0., -.04, 0), (0., .04, 0), (.02, -.115, 0), (.02, .115, 0), (.01, 0., 1), (.03, -.075, 1)][:n]
        for c, (ox, oy, layer) in enumerate(pile):
            if k == 'eggplant':
                L = R.uniform(.2, .26); rr = R.uniform(.026, .032)
                d = Vector((1, R.uniform(-.12, .12), 0)).normalized()
                c0 = Vector((ox, oy, rr + layer * rr * 1.5))
                pts = [c0 + d * (L * (q / 14 - .5)) + Vector((0, 0, -.012 * math.sin(math.pi * q / 14))) for q in range(15)]
                loft(f'Eggplant_{c}', pts, lambda t, rr=rr: rr * (.32 + .68 * math.sin(math.pi * min(1, t / .78) ** .9 * .5)) * (1 if t < .85 else math.sqrt(max(0., 1 - ((t - .85) / .15) ** 2))) + .002,
                     18, P['skin'], R, grain=tuple(d), uvw=.9)
                cap0 = pts[0]
                loft(f'Eggplant_Cap_{c}', [cap0 - d * .004 + d * (.03 * q / 3) for q in range(4)], lambda t, rr=rr: rr * .42 * (1 + .3 * t), 15, P['cap'], R, lobes=5, lobe_amp=.3, grain=tuple(d), uvw=.4)
                along(f'Eggplant_Stem_{c}', tuple(cap0 - d * .004), tuple(cap0 - d * .03 + Vector((0, 0, .006))), .0045, P['cap'], verts=6, bevel=0., grain=tuple(d), uvw=.3)
            else:                              # sweet potato: a spindle, tapering to a thin root at each end, a few shallow knobs
                L = R.uniform(.15, .2); rr = R.uniform(.032, .04)
                d = Vector((1, R.uniform(-.3, .3), 0)).normalized(); s2 = Vector((-d.y, d.x, 0))
                c0 = Vector((ox, oy, rr * .92 + layer * rr * 1.5))
                bend = R.uniform(-.015, .015); bumps = [R.uniform(-.08, .1) for _ in range(5)]
                pts = [c0 + d * (L * (t - .5)) + s2 * (bend * math.sin(math.pi * t)) for t in [q / 22 for q in range(23)]]

                def prof(t, rr=rr, b=bumps):
                    body = math.sin(math.pi * min(1., max(0., (t - .04) / .92))) ** .75
                    knob = 1 + b[min(4, int(t * 5))] * math.sin(math.pi * (t * 5 % 1)) ** 2
                    return rr * body * knob + .0015
                loft(f'SweetPotato_{c}', pts, prof, 20, P['skin'], R, lobes=3, lobe_amp=.04, flat=.88, grain=tuple(d), uvw=.9)
    elif k == 'pumpkin':                     # a squat ribbed pumpkin: ten broad lobes with narrow grooves, dimpled at both poles
        Rp = R.uniform(.15, .17) if not V.get('green') else R.uniform(.12, .14); hp = Rp * .6
        nlat, nlon = 24, 100; Vv, F = [], []
        for j in range(1, nlat):
            ph = math.pi * j / nlat
            for i in range(nlon):
                th = math.tau * i / nlon
                rib = .9 + .1 * abs(math.cos(5 * th)) ** .3
                r = Rp * math.sin(ph) * rib
                z = hp * (1 - math.cos(ph)) + .02 * math.exp(-(ph / .45) ** 2) - .04 * math.exp(-((math.pi - ph) / .5) ** 2)
                Vv.append((r * math.cos(th), r * math.sin(th), z))
        for j in range(nlat - 2):
            for i in range(nlon):
                a, b = j * nlon + i, j * nlon + (i + 1) % nlon
                F.append((a, b, b + nlon, a + nlon))
        Vv.append((0., 0., .022)); p0 = len(Vv) - 1
        top = 2 * hp - .042; Vv.append((0., 0., top)); p1 = len(Vv) - 1
        L1 = (nlat - 2) * nlon
        for i in range(nlon):
            F.append(((i + 1) % nlon, i, p0)); F.append((L1 + i, L1 + (i + 1) % nlon, p1))
        mesh('Pumpkin_Body', Vv, F, P['skin'], smooth=True, grain='z', uvw=1.)
        pts = [Vector((.006 * math.sin(q * .5), .004 * q / 6, top - .004 + .055 * q / 6)) for q in range(7)]
        loft('Pumpkin_Stem', pts, lambda t: .014 * (1 - .35 * t) + .006 * (1 - t) ** 6, 10, P['cap'], R, lobes=5, lobe_amp=.15, grain='z', uvw=.4)
    elif k == 'gourd':                         # bottle gourd lying on its side: a big lower bulb, a waist, a smaller upper bulb, a stub of stem
        for c in range(n):
            s_ = 1 - .12 * c; L = R.uniform(.27, .3) * s_
            Rl, Ru, wst = .29 * L, .17 * L, .1 * L
            d = Vector((1, R.uniform(-.2, .2), 0)).normalized(); oy = (c - (n - 1) / 2) * .15

            def prof(x, Rl=Rl, Ru=Ru, wst=wst, L=L):
                lo = Rl * math.sqrt(max(0., 1 - ((x - Rl) / Rl) ** 2))
                up = Ru * math.sqrt(max(0., 1 - ((x - (L - Ru)) / Ru) ** 2))
                mid = wst if Rl * .9 < x < L - Ru * .8 else 0.
                return (lo ** 6 + up ** 6 + mid ** 6) ** (1 / 6) + .0015
            ts = [(1 - math.cos(math.pi * q / 34)) / 2 for q in range(35)]
            pts = [Vector((0, oy, 0)) + d * (L * (t - .45)) + Vector((0, 0, Rl + (Ru - Rl) * max(0., (t - .3) / .7) * .8)) for t in ts]
            loft(f'Gourd_{c}', pts, lambda t, ts=ts, pf=prof, L=L: pf(ts[min(34, int(round(t * 34)))] * L), 22, P['skin'], R, grain=tuple(d), uvw=.9)
            tip = pts[-1]
            along(f'Gourd_Stem_{c}', tuple(tip - d * .004), tuple(tip + d * .028 + Vector((0, 0, .008))), .0045, P['cap'], verts=6, bevel=0., grain=tuple(d), uvw=.3)
    elif k == 'scallion':                    # a tied bunch lying on the table: white shafts, flattened green leaves that fan out, droop to the table and taper to a point
        rb = .0076 * 2 * math.sqrt(n / math.pi) * 1.05                    # the bunch as wide as its stalks need: packed side by side, not through one another
        for c in range(n):
            R.uniform(0, math.tau); R.random()
            a = c * 2.39996 + .4; rr = rb * math.sqrt((c + .5) / n)        # sunflower packing over the bunch's section
            y, z = rr * math.cos(a), rb * .85 + .002 + rr * math.sin(a) * .85
            wl = R.uniform(.1, .13); x0 = -.21 + R.uniform(0, .015) * 0 + .0012 * (c * 7 % n); rw = R.uniform(.0058, .0072)   # root ends a step apart (no two cut faces on one plane)
            loft(f'Scallion_White_{c}', [Vector((x0 + wl * q / 6, y, z)) for q in range(7)], lambda t, r=rw: r * (1.12 - .25 * t), 9, P['white'], R, flat=.85, spin=c * 2.39996, grain='x', uvw=.6)   # each turned: packed shafts not face on face
            loft(f'Scallion_Plate_{c}', [Vector((x0 - .003 * q, y, z)) for q in range(2)], lambda t, r=rw: r * .9, 9, P['root'], R, spin=c * 2.39996, grain='x', detail=1, uvw=.2)
            for q in range(R.randint(8, 12)):    # hair roots from the root plate
                sd = Vector((-1, R.uniform(-1, 1), R.uniform(-.8, .5))).normalized(); Lr = R.uniform(.01, .025)
                fp = [Vector((x0 - .003, y, z)) + sd * (Lr * t) + Vector((0, 0, -.006 * t * t)) for t in (0., .33, .66, 1.)]
                loft(f'Scallion_Root_{c}_{q}', fp, lambda t: .0006 * (1 - .5 * t) + .0002, 4, P['root'], R, grain='x', detail=2, uvw=.2)
            nlf = R.randint(3, 4); fan = R.uniform(.5, 1.4)
            for lf in range(nlf):
                Lg = R.uniform(.2, .3); sy = (lf - (nlf - 1) / 2) * .012 * fan + y * .8 + R.uniform(-.006, .006)
                kink = R.uniform(.45, .8) if R.random() < .3 else None; kd = R.choice((-1, 1)) * R.uniform(.015, .035)
                xs = x0 + wl - .012 + .0015 * lf                                  # each leaf springs a little further up than the last
                rest = .0035 + .0009 * ((c * 4 + lf) * 7 % 23)                 # leaves lie on one another, each at its own height, not face on face
                gp = []
                for q in range(15):
                    t = q / 14
                    zz = z * (1 - t ** 1.5) + rest * t ** 1.5 + .007 * math.sin(math.pi * t) * (1 - t)      # rising a little, then lying on the table
                    yy = y + (sy - y) * min(1., t * 1.6) + (kd * (t - kink) if kink and t > kink else 0.)
                    gp.append(Vector((xs + Lg * t, yy, zz)))
                loft(f'Scallion_Leaf_{c}_{lf}', gp, lambda t, r=rw: r * .8 * (1 - t) ** .55 + .0004, 8, P['green'] if (c + lf) % 3 else P['green2'], R,
                     flat=.62, spin=(c * 4 + lf) * 2.39996, grain='x', detail=0 if lf < 2 else 1, uvw=.6)
        for s in range(3):
            torus('Scallion_Tie', (-.12 + s * .008, 0., rb * .85 + .002), rb + .0085, .0025, P['straw'], rot=(0, math.pi / 2, 0), major=24, minor=5, grain='x', uvw=.4)
    elif k == 'shoot':
        for c in range(n):
            L = R.uniform(.26, .32); rb = R.uniform(.045, .055); oy = (c - (n - 1) / 2) * .11
            d = Vector((1, R.uniform(-.15, .15), 0)).normalized(); c0 = Vector((0, oy, rb))
            for sh in range(6):                # overlapping sheaths, each a cone wrapping the one above, pointed tips
                t0 = sh / 7; t1 = min(1., t0 + .38)
                pts = [c0 + d * (L * (t0 + (t1 - t0) * q / 8 - .5)) + Vector((0, 0, -rb * .15 * (t0 + (t1 - t0) * q / 8))) for q in range(9)]
                loft(f'Shoot_Sheath_{c}_{sh}', pts, lambda t, t0=t0, t1=t1, rb=rb: rb * (1 - (t0 + (t1 - t0) * t)) ** .9 * (1 + .06 * (1 - t)) + .002 + .0015 * (6 - sh),
                     16, P['sheath'], R, grain=tuple(d), uvw=.8)
            tip = c0 + d * (L * .5) + Vector((0, 0, -rb * .15))
            loft(f'Shoot_Tip_{c}', [tip - d * .03 + d * (.05 * q / 4) for q in range(5)], lambda t: .009 * (1 - t) + .001, 8, P['tip'], R, grain=tuple(d), uvw=.3)
    S['goods'] = dict(kind=k, items=n)
    settle()


# ------------------------------------------------------------------ register and checks
def note(aid):
    if aid in HEAPS:
        V = HEAPS[aid]; zh = BEAN[V['kind']][3]; r0, ay, _ = fit_of(V['fits'])
        return (f'{zh}一堆（概念圖 3 攤上竹籃裡的豆和米）：底圈直徑 {2 * r0:.2f} m，正好是 BK01_{V["fits"]} 的內口，放在它的 Socket_Goods 上；'
                f'堆高 {V["h"]:.2f} m，表面一顆一顆的豆粒烘在法線和顏色貼圖，上面再撒一層真的幾何豆粒，輪廓看得出是豆。原點在底部中心。沒有碰撞。')
    if aid in TRAYS:
        V = TRAYS[aid]
        return (f'乾辣椒竹盤（直徑 {2 * V["rt"]:.2f} m，{V["n"]} 根；概念圖 3）：和 BK01 淺竹盤同一種竹編盤，上面攤兩層曬乾的辣椒（和 YP08 辣椒串同一種辣椒、同一種暗紅），'
                '放在 MS01 桌面上。原點在底部中心。沒有碰撞。')
    if aid in HERBS:
        V = HERBS[aid]
        return (f'一捆{HERB_ZH[V["kind"]]}（長 {V["L"]:.2f} m，約 {V["n"]} 根；概念圖 3 攤上的藥材捆）：橫放，中間用麻繩紮緊，兩頭散開；沒有標籤、沒有寫字。'
                '放得進提籃，也可以直接放在 MS01 桌面。原點在底部中心。沒有碰撞。')
    V = VEG[aid]
    return (f'{VEG_ZH[V["kind"]]}（{V["n"]} 個；概念圖 3 攤上的蔬菜）：形狀的起伏做在幾何上（南瓜的瓣、白菜一片片的葉、竹筍一層層的殼、蔥一根根），'
            '大小放得進 BK01 提籃或大圓籃，也可以直接放在 MS01 桌面。原點在底部中心。沒有碰撞。')


def register(ASSETS):
    common = dict(kind='goods', cond='diligent', tex=1024, ver='v001', slot='A1_QingxiVillage_StallGoods', minTier='standard', clamp_max=.03,
                  uv_shape='CONVEX', atlases={'Main': ['Main', 'Detail_Small']}, hidden_uvw_scale=.25, no_collision=True, rebase_lowest=True,
                  origin='bottom centre (z = 0 at the lowest point), front -Y', ref='ST01-stall-goods/ST01-concept3',
                  reference='art/references/ST01-stall-goods/ (crops of A1_concept_3_landmark stall goods; the older art/references/ST01/ is the mountain-city street furniture set)', based_on='new piece (work pack 2026-11-28 ST01)')
    groups = [(HEAPS, build_heap, 'heap'), (TRAYS, build_chili_tray, 'tray'), (HERBS, build_herb, 'herb'), (VEG, build_veg, 'veg')]
    for table, fn, g in groups:
        for aid in table:
            zh = {'heap': lambda a: BEAN[HEAPS[a]['kind']][3] + '堆 ' + a[-1], 'tray': lambda a: '乾辣椒竹盤 ' + a[-1],
                  'herb': lambda a: '藥材捆 ' + a[-1], 'veg': lambda a: VEG_ZH[VEG[a]['kind']] + ' ' + a[-1]}[g](aid)
            ASSETS['ST01_' + aid] = dict(common, zh=zh, palette=(lambda aid=aid: palette(aid)), build=(lambda P, aid=aid, fn=fn: fn(P, aid)),
                limit=(.62, .62, .5), box=((-.31, -.31, 0.), (.31, .31, .5)), group=g,
                method=f'procedural mesh construction (art/source/village-houses-b/st_goods.py, {g}); procedural shaders baked to one 1024 atlas (Main), one material',
                note=note(aid))


def goods_checks(aid, check, cfg):
    from ti_core import S as S_
    objs = list(S_['lods'][0].values()); xs, ys, zs = [], [], []
    for o in objs:
        M = o.matrix_world
        for vv in o.data.vertices:
            p = M @ vv.co; xs.append(p.x); ys.append(p.y); zs.append(p.z)
    dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    big = max(dx, dy, dz)
    check('size_0.2_to_0.6_m', .2 - .005 <= big <= .6 + .005, {'largest_dimension_m': round(big, 3)})
    check('fits_on_ms01_table', min(dx, dy) <= .66 and dz <= .45, {'footprint_m': [round(dx, 3), round(dy, 3)], 'height_m': round(dz, 3),
                                                                  'table_m': [2.16, .68], 'note': 'MS01 A-D table 2.16 x 0.68 m'})
    g = S_['goods']
    if g['kind'] == 'heap':
        tgt = g['target']; r0 = g['fit_r']
        check('fits_named_basket', abs(dx / 2 - r0) < .006, {'basket': tgt, 'basket_inner_radius_m': round(r0, 3), 'heap_half_width_m': round(dx / 2, 3)})
    return {'dims_m': [round(dx, 3), round(dy, 3), round(dz, 3)], **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in g.items()}}
