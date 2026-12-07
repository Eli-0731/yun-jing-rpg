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
from ti_core import S, cyl, lathe, sphere, socket, tube, xf, T, RZ, mesh
from cr_parts import pole, xlash, lash, sheet, rbox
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
VAR = {
    1: dict(hang='HHLHYHLCC', trays=('bean', 'millet', 'root'), baskets=2, cloth=True),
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
    return P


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
    zf = Z_HANG; rh = .032
    pole('Hang_Pole', (-XL / 2, -PY - RU - rh + .006, zf), (XL / 2, -PY - RU - rh + .006, zf + .01), rh, rh * .9, P['culm'], node_gap=.4, seed=3,
         seg=12, group='Wood')
    for sx in (-1, 1):
        _xl(f'Lash_Hang_{sx}', (sx * PX, -PY - RU * .5 - rh * .5, zf), (0, 0, 1), RU, (1, 0, 0), rh, .004, P['twine'])
        zs = H - .16
        pole(f'Top_Side_{sx}', (sx * (PX + RU + .024), -PY - .1, zs), (sx * (PX + RU + .024), PY + .1, zs + .01), .026, .024, P['culm'],
             node_gap=.4, seed=7 + sx, seg=10, group='Wood')
        for sy in (-1, 1):
            _xl(f'Lash_TopSide_{sx}{sy}', (sx * (PX + RU * .5 + .012), sy * PY, zs), (0, 0, 1), RU, (0, 1, 0), .026, .0038, P['twine'])
    pole('Top_Back', (-XL / 2 + .08, PY + RU + .024, H - .22), (XL / 2 - .08, PY + RU + .024, H - .21), .026, .024, P['culm'], node_gap=.4, seed=11,
         seg=10, group='Wood')
    # shelves: side bearers, front/back rails, slats
    for zt, nm in ((Z_SHELF, 'Shelf'), (Z_LOW, 'Low')):
        zb = zt - .045
        for sx in (-1, 1):
            pole(f'{nm}_Bearer_{sx}', (sx * (PX - RU - .022), -PY - .08, zb), (sx * (PX - RU - .022), PY + .08, zb + .006), .022, .021, P['culm'],
                 node_gap=.4, seed=R.randrange(99), seg=10, group='Wood')
            for sy in (-1, 1):
                _xl(f'Lash_{nm}_{sx}{sy}', (sx * (PX - RU * .5 - .011), sy * PY, zb), (0, 0, 1), RU, (0, 1, 0), .022, .0035, P['twine'])
        for sy in (-1, 1):
            pole(f'{nm}_Rail_{sy}', (-PX - .1, sy * (PY - RU - .02), zb + .03), (PX + .1, sy * (PY - RU - .02), zb + .034), .02, .019, P['culm'],
                 node_gap=.42, seed=R.randrange(99), seg=10, group='Wood')
        n = 11 if nm == 'Shelf' else 9
        for i in range(n):
            y = -PY + .06 + i * (2 * PY - .12) / (n - 1)
            pole(f'{nm}_Slat', (-PX + RU + .01, y + R.uniform(-.006, .006), zt - .012), (PX - RU - .01, y + R.uniform(-.006, .006), zt - .011),
                 .012, .012, P['culm'], node_gap=.45, seed=R.randrange(999), seg=5, group='Wood')
    # crossed braces at the back
    yb = PY + RU + .02
    for a, b in (((-PX, yb, .25), (PX, yb, H - .32)), ((PX, yb, .25), (-PX, yb, H - .32))):
        pole('Back_Brace', a, b, .02, .019, P['culm'], node_gap=.42, seed=R.randrange(99), seg=10, group='Wood')
    d = Vector((2 * PX, 0, H - .57)).normalized()
    _xl('Lash_Brace_X', (0., yb, (.25 + H - .32) / 2), tuple(d), .02, (-d.x, 0, d.z), .02, .0035, P['twine'])
    for sx in (-1, 1):
        _l(f'Lash_Brace_{sx}', (sx * (PX - .03), yb - .005, .27), (0, 0, 1), RU, .05, .0035, P['twine'], turns=4)
        _l(f'Lash_Brace_Top_{sx}', (sx * (PX - .03), yb - .005, H - .34), (0, 0, 1), RU, .05, .0035, P['twine'], turns=4)


# ------------------------------------------------------------------ hanging goods
def _cord(x, z0, z1, P, R):
    tube('Hang_Cord', [(x, -PY - RU - .032 + .006, z0), (x + R.uniform(-.005, .005), -PY - RU - .026, z1)], .0035, P['twine'], res=4, detail=1, group='Wood')


def herb_bundle(P, R, x, kind):
    """A tied bunch hung upside down: stems up to the tie, sprigs fanning down with leaves (H), yellow flower heads (Y) or lavender
    spikes (L) at the bottom."""
    top = Z_HANG - .035; L0 = R.uniform(.07, .1); kz = top - L0
    _cord(x, top, kz, P, R)
    lathe('Herb_Tie', [(0., -.01), (.018, -.01), (.022, 0.), (.022, .022), (.018, .03), (0., .03)], (x, -PY - RU - .026, kz - .015), P['twine'], seg=10,
          detail=1, group='Wood')
    K = Vector((x, -PY - RU - .026, kz - .02))
    n = R.randint(14, 16) if kind != 'L' else R.randint(24, 28)
    Ls = R.uniform(.46, .56) if kind != 'L' else R.uniform(.36, .44)
    for s in range(n):
        a = R.uniform(0, math.tau); spread = R.uniform(.05, .3)
        d = Vector((math.sin(spread) * math.cos(a), math.sin(spread) * math.sin(a) * .7, -math.cos(spread))).normalized()
        L = Ls * R.uniform(.75, 1.)
        tip = K + d * L
        tube('Herb_Stem', [tuple(K + Vector((0, 0, .04))), tuple(K), tuple(tip)], .0025, P['stem'], res=4, detail=1, group='Wood')
        if kind == 'L':
            q = tip + d * .035
            sphere('Lavender_Spike', tuple(q), .011, P['lavender'], scale=(1, 1, 3.6), seg=8, ring=6, detail=1, group='Wood').rotation_euler = \
                d.to_track_quat('Z', 'Y').to_euler()
            continue
        nl = R.randint(5, 6)
        for k in range(nl):
            t = .22 + .78 * k / (nl - 1); b = K + d * (L * t)
            side = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized()
            out = (side * R.choice((-1, 1)) * math.cos(k * 2.1) + d.cross(side) * math.sin(k * 2.1)).normalized()
            ll = R.uniform(.07, .1)
            leaf_dir = (out * .55 + d * .8).normalized()
            from ti_core import leaf_petal
            leaf_petal('Herb_Leaf', tuple(b), tuple(b + leaf_dir * ll), ll * .17, P['leaf'] if (s + k) % 3 else P['leaf2'], lift=.25, detail=1,
                       group='Wood', grain='z')
        if kind == 'Y':
            for j in range(4):
                c = tip + Vector((R.uniform(-.012, .012), R.uniform(-.012, .012), R.uniform(-.01, .01)))
                sphere('Yellow_Flower', tuple(c), R.uniform(.009, .013), P['yellow'], scale=(1, 1, .7), seg=6, ring=4, detail=1, group='Wood')
    V['low'] = min(V.get('low', 9.), K.z - Ls - .05)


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


def hanging(P, R):
    kinds = VAR[V['var']]['hang']; n = len(kinds)
    for i, k in enumerate(kinds):
        x = -1.02 + 2.04 * i / (n - 1) + R.uniform(-.02, .02)
        if k in 'HYL': herb_bundle(P, R, x, k)
        elif k == 'C': chilli_string(P, R, x)
        elif k == 'N': corn_bunch(P, R, x)


# ------------------------------------------------------------------ shelf goods
def fill(P, R, x, y, z, Rr, kind):
    """What lies in a tray: a low mound (beans, millet), a scatter of slices (root), or chillies / herb sprigs."""
    if kind in ('bean', 'millet'):
        prof = [(0., .05), (Rr * .3, .046), (Rr * .6, .033), (Rr * .85, .014), (Rr * .95, .004), (Rr * .95, 0.), (0., 0.)]
        lathe(f'Tray_{kind.title()}', prof[::-1], (x, y, z), P[kind], seg=32, detail=0, group='Wood', grain='z')
        if kind == 'bean':      # loose beans on the mound so it reads as a heap, not a disc
            for k in range(80):
                a = R.uniform(0, math.tau); r = Rr * .9 * math.sqrt(R.random()); hz = z + .05 * (1 - (r / Rr) ** 1.6) + .004
                sphere('Bean', (x + r * math.cos(a), y + r * math.sin(a), hz), .0105, P['bean'], scale=(1.3, .9, .8), seg=6, ring=4, detail=2, group='Wood')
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
    xs = (-.74, 0., .74); Rt = .33
    for x, kind in zip(xs, v['trays']):
        if kind is None: continue
        if kind == 'stood':      # leaning against the back pole, standing on its rim
            vc.bamboo_tray(P, (x, PY - .14, Z_SHELF + Rt * .97), R=Rt, tilt=math.radians(-74))
            continue
        x += R.uniform(-.03, .03); y = R.uniform(-.04, .02)
        with xf(T(x, y, Z_SHELF + .006) @ RZ(R.uniform(0, math.tau))):
            vc.bamboo_tray(P, (0., 0., 0.), R=Rt, tilt=0.)
        fill(P, R, x, y, Z_SHELF + .006 + .012, Rt - .05, kind)
    for i in range(v['baskets']):
        x = (-.55, .5)[i] + R.uniform(-.04, .04)
        vc.bamboo_basket(P, 'Bamboo_Basket', (x, R.uniform(-.06, .04), Z_LOW + .002), s=1.25 if i == 0 else 1.1)
        if i == 0 and v['cloth']:
            s = 1.25; zr = Z_LOW + .002 + .224 * s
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


def build_for(var):
    def build(P):
        V.clear(); V['var'] = var
        R = random.Random(f'MS04_0{var}')
        frame(P, R); hanging(P, R); shelf_goods(P, R); growth(P, R)
        socket('Socket_Front', (0., -PY - .45, 0.), rot=(0, 0, math.pi))
        socket('Socket_ShelfTop', (0., 0., Z_SHELF))
        S['collision_mesh'] = collision()
        S['prop'] = dict(kind='ms04')
    return build


def checks(aid, check, cfg):
    import ti_pipeline as pl
    objs = list(S['lods'][0].values()); lo, hi = pl.eval_bounds(objs); d = hi - lo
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
        ASSETS[aid] = dict(common, zh=zh[k], build=build_for(k), note=NOTES[k])
