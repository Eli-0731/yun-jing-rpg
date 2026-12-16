"""BK01 bamboo baskets (work pack 2026-11-28 B-150h batch C: 提籃、大圓籃、淺竹盤, 0.3-0.8 m, 30 in all; concepts 3 and 6).
The work pack: the weave modelled in the shape (at least on the near side), the handles bent.
Every basket here is woven all round in geometry (bk_weave): upright stakes and horizontal weavers going over and under each other,
a base of crossing strips, a rim clamped between an outer and an inner flat hoop and lashed with rattan, a foot hoop under the base.
提籃 (carry baskets, CarryBasket_A-J): a bent split-bamboo handle over the top, its ends pushed down outside the wall and lashed.
大圓籃 (big open baskets, RoundBasket_A-J): wide or tall, some bellied, some with hemp loops for lifting.
淺竹盤 (shallow trays, ShallowTray_A-J): a dished sheet of crossing strips turned up at the edge into the rim hoops.
Origin: bottom centre (z = 0 under the foot hoop), front -Y. Socket_Goods: centre of the opening at the height ST01 goods sit on
(their base disc fits the inner rim); carry baskets also Socket_Hang at the top of the handle.
"""
import math, random
from mathutils import Vector
import vl_mats
import ti_mats as tm
import mk_mats as mm
import fr_parts as FP
from ti_core import S, socket, torus
import bk_weave as BW

# kind: carry / round / tray. rb, rt: base and rim radius (x); ay: y scale; p: section superellipse exponent; H: rim height;
# belly: extra radius at mid height; hh: handle rise above the rim; pitch: stake spacing (m); age: 0 new .. 1 old and grey
VARIANTS = {
    'CarryBasket_A': dict(kind='carry', rb=.12, rt=.165, H=.19, hh=.21, pitch=.016, age=.35, seed=1),
    'CarryBasket_B': dict(kind='carry', rb=.15, rt=.2, ay=.72, H=.17, hh=.19, pitch=.017, age=.5, seed=2),
    'CarryBasket_C': dict(kind='carry', rb=.13, rt=.165, p=3.4, H=.16, hh=.23, pitch=.016, age=.3, seed=3),
    'CarryBasket_D': dict(kind='carry', rb=.095, rt=.125, H=.14, hh=.16, pitch=.014, age=.2, seed=4),
    'CarryBasket_E': dict(kind='carry', rb=.13, rt=.155, H=.27, hh=.2, pitch=.016, age=.45, seed=5),
    'CarryBasket_F': dict(kind='carry', rb=.15, rt=.19, ay=.7, H=.18, hh=.2, pitch=.017, age=.85, seed=6),
    'CarryBasket_G': dict(kind='carry', rb=.13, rt=.16, p=3.4, H=.17, hh=.22, pitch=.016, age=.9, seed=7, mend=True),
    'CarryBasket_H': dict(kind='carry', rb=.12, rt=.16, H=.18, hh=.2, pitch=.016, age=.0, seed=8),
    'CarryBasket_I': dict(kind='carry', rb=.19, rt=.24, ay=.74, H=.2, hh=.24, pitch=.018, age=.55, seed=9),
    'CarryBasket_J': dict(kind='carry', rb=.13, rt=.17, H=.2, hh=.21, pitch=.016, age=.4, seed=10, twill=2),
    'RoundBasket_A': dict(kind='round', rb=.21, rt=.27, H=.3, pitch=.024, age=.4, seed=11),
    'RoundBasket_B': dict(kind='round', rb=.29, rt=.37, H=.22, pitch=.026, age=.5, seed=12),
    'RoundBasket_C': dict(kind='round', rb=.19, rt=.21, H=.52, pitch=.025, age=.45, seed=13, loops=True),
    'RoundBasket_D': dict(kind='round', rb=.21, rt=.26, p=3.2, H=.28, pitch=.024, age=.35, seed=14),
    'RoundBasket_E': dict(kind='round', rb=.17, rt=.2, belly=.07, H=.4, pitch=.023, age=.5, seed=15),
    'RoundBasket_F': dict(kind='round', rb=.21, rt=.27, H=.3, pitch=.024, age=.9, seed=16, mend=True),
    'RoundBasket_G': dict(kind='round', rb=.28, rt=.36, H=.24, pitch=.026, age=.3, seed=17, twill=2),
    'RoundBasket_H': dict(kind='round', rb=.23, rt=.29, H=.34, pitch=.024, age=.55, seed=18, loops=True),
    'RoundBasket_I': dict(kind='round', rb=.15, rt=.33, H=.25, pitch=.025, age=.4, seed=19),
    'RoundBasket_J': dict(kind='round', rb=.19, rt=.21, H=.5, pitch=.025, age=.85, seed=20, loops=True),
    'ShallowTray_A': dict(kind='tray', rt=.3, H=.07, pitch=.02, age=.4, seed=21),
    'ShallowTray_B': dict(kind='tray', rt=.225, H=.06, pitch=.017, age=.3, seed=22),
    'ShallowTray_C': dict(kind='tray', rt=.37, H=.085, pitch=.022, age=.5, seed=23),
    'ShallowTray_D': dict(kind='tray', rt=.25, H=.065, pitch=.018, age=.85, seed=24),
    'ShallowTray_E': dict(kind='tray', rt=.38, H=.06, pitch=.024, age=.45, seed=25),
    'ShallowTray_F': dict(kind='tray', rt=.31, ay=.74, H=.07, pitch=.02, age=.35, seed=26),
    'ShallowTray_G': dict(kind='tray', rt=.275, H=.07, pitch=.019, age=.4, seed=27, twill=2),
    'ShallowTray_H': dict(kind='tray', rt=.2, H=.05, pitch=.014, age=.2, seed=28),
    'ShallowTray_I': dict(kind='tray', rt=.35, H=.075, pitch=.026, age=.55, seed=29, open_=True),
    'ShallowTray_J': dict(kind='tray', rt=.325, H=.07, pitch=.021, age=.9, seed=30, mend=True),
}
KIND_ZH = dict(carry='提籃', round='大圓籃', tray='淺竹盤')


def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


def palette(aid):
    return palette_age(VARIANTS[aid]['age'])


def palette_age(a):
    P = vl_mats.palette('diligent')
    # new split bamboo is honey-straw with a green cast; it greys and darkens with years of use (concept 6's baskets: warm tan)
    straw = mix((.36, .215, .075), (.2, .15, .085), a); green = mix((.23, .17, .05), (.14, .11, .065), a)
    P['strip'] = mm.bamboo('BK_Strip', green=green, straw=straw)
    P['strip_dark'] = mm.bamboo('BK_Strip_Inner', green=tuple(c * .8 for c in green), straw=tuple(c * .82 for c in straw))
    P['rim'] = mm.bamboo('BK_Rim', green=tuple(c * .75 for c in green), straw=tuple(c * .78 for c in straw))
    P['rattan'] = mm.hemp('BK_Rattan', mix((.2, .13, .055), (.13, .1, .065), a), twist=260.0)
    P['hemp'] = mm.hemp('BK_Hemp', (.15, .11, .06), twist=200.0)
    return P


def body_of(V):
    rb, rt, H, be = V.get('rb', V['rt'] * .8), V['rt'], V['H'], V.get('belly', 0.)
    if V['kind'] == 'tray':
        return None
    z0 = .018                                 # the wall starts on the base, above the foot hoop
    radius = lambda v: rb + (rt - rb) * (v ** .85) + be * math.sin(math.pi * v) ** 1.5
    z = lambda v: z0 + (H - z0 - .012) * v
    return BW.Body(radius, z, V.get('p', 2.), 1., V.get('ay', 1.))


def build_bk01(P, aid):
    V = VARIANTS[aid]; R = random.Random(V['seed']); kind = V['kind']
    S['bk'] = dict(kind=kind)
    if kind == 'tray': return build_tray(P, aid, V, R)
    B = body_of(V); H = V['H']
    tone = (.0, .9) if V['age'] < .7 else (.2, 1.)
    per = B.perimeter(.5); ns = max(24, int(round(per / V['pitch'] / 2)) * 2)
    wall_h = B.z(1) - B.z(0); nr = max(6, int(round(wall_h / (V['pitch'] * .95))))
    BW.wall('BK_Wall', B, ns, nr, P['strip'], P['strip'], R, sw=V['pitch'] * .62, ww=wall_h / nr * .92, h=.0026,
            twill=V.get('twill', 1), tone=tone, uvw=.6)
    S['bk'].update(stakes=ns, weavers=nr)
    # the base: crossing strips under the wall, clipped to the base section
    rb = B.radius(0.); p, ay = B.p, B.ay
    BW.grid('BK_Base', rb - .003, lambda x, y: .012 + .006 * (1 - (x * x + y * y) / (rb * rb)), V['pitch'] * 1.05, P['strip_dark'], R,
            h=.0024, shape=(p, 1., ay), twill=1, tone=tone, uvw=.6)
    # foot hoop under the base edge, two flat rim hoops clamping the top of the wall, rattan lashing round them
    BW.hoop('BK_Foot', B, 0., .0075, P['rim'], out=.003, z=-.0105, k=64, grain='z', uvw=.5)
    BW.hoop('BK_RimOuter', B, 1., 0., P['rim'], out=.0055, z=.004, k=72, rect=(.017, .005), R=R, uvw=.5)
    BW.hoop('BK_RimInner', B, 1., 0., P['rim'], out=-.0055, z=.004, k=72, rect=(.017, .005), R=R, uvw=.5)
    zr = B.z(1) + .004
    n_l = max(8, int(per / .075)); lash = []
    for i in range(n_l):
        if V.get('mend') and .29 < i / n_l < .43: continue   # the mended stretch (its hemp from u = .3 to .42) has no rattan turns
        p0, nn = B.at(i / n_l, 1.)
        T = (B.at(i / n_l + .002, 1.)[0] - B.at(i / n_l - .002, 1.)[0]).normalized()
        lash.append((Vector((p0.x, p0.y, zr)), (T, math.atan2(T.y, T.x))))
    BW.wraps('BK_Lash', [c for c, _ in lash], [a for _, a in lash], .0105, .0016, P['rattan'], turns=2, detail=1, grain='z', uvw=.3)
    if V.get('mend'):                         # a mended stretch of rim: a greyer strip bound tight with fresh hemp
        for k in range(10):
            u = .3 + .12 * k / 9; p0, nn = B.at(u, 1.)
            T = (B.at(u + .002, 1.)[0] - B.at(u - .002, 1.)[0]).normalized()
            torus('BK_Mend', (p0.x, p0.y, zr), .0115, .0019, P['hemp'], rot=(math.pi / 2, 0, math.atan2(T.y, T.x) - math.pi / 2), major=12, minor=4, grain='z', uvw=.3)
    top = zr + .006
    if kind == 'carry':
        top = handle(P, B, V, R, zr)
    if V.get('loops'):
        for sx in (-1, 1):                    # hemp loops through the wall under the rim, to lift it by
            p0, nn = B.at(0. if sx > 0 else .5, .9)
            c = p0 + nn * .012
            torus('BK_Loop', tuple(c - Vector((0, 0, .02))), .028, .004, P['hemp'], rot=(math.pi / 2, 0, 0), major=20, minor=6, grain='z', uvw=.4)
    S['bk'].update(rim_z=zr, top=top, inner_r=B.radius(1.) - .012)
    socket('Socket_Goods', (0., 0., zr - .03))
    # collision: an octagonal prism round the body (the handle is left out: nothing is stopped by it), carried up to 0.5 m whatever the
    # basket's height so a walker (step offset 0.3 m) never steps up onto a low basket (as MS01's table is taken up to chest height)
    Vv, F = [], []
    secs = []
    for z, v in ((0., 0.), (zr, 1.), (max(zr + .01, .5), 1.)):
        r = B.radius(v) + .01
        secs.append([(r * math.cos(t) * (1 if B.p < 3 else 1.06), r * B.ay * math.sin(t) * (1 if B.p < 3 else 1.06), z) for t in [i * math.tau / 8 + math.pi / 8 for i in range(8)]])
    FP.hull_loft(Vv, F, secs)
    S['collision_mesh'] = (Vv, F)


def handle(P, B, V, R, zr):
    """A bent strip of split bamboo over the top from side to side (x), its ends down outside the wall, lashed at the rim."""
    hh = V['hh']; X = B.at(0., 1.)[0].x + .007
    pts, nrm = [], []
    for k in range(6):                        # down the outside of the wall on the left, from about mid height
        v = .45 + .55 * k / 5; p, n = B.at(.5, v, .0065); pts.append(p); nrm.append(n)
    for k in range(1, 24):                    # the arch
        t = k / 24; a = math.pi * t
        x = -X * math.cos(a); z = zr + hh * math.sin(a) ** .85
        pts.append(Vector((x, 0., z))); nrm.append(Vector((x / X * .6, 0., math.sin(a))).normalized())
    for k in range(6):
        v = 1. - .55 * k / 5; p, n = B.at(0., v, .0065); pts.append(p); nrm.append(n)
    BW.ribbons('BK_Handle', [(pts, nrm)], .021, .0075, P['rim'], R, uvw=.6)
    # rattan binding: where the handle meets the rim, and a grip wrapped round the middle of the arch
    for sx in (-1, 1):
        for s in range(5):
            torus('BK_HandleLash', (sx * (X - .001), 0., zr - .018 + s * .0085), .0135, .0018, P['rattan'], major=12, minor=4, detail=1, grain='z', uvw=.3)
    for s in range(15):
        a = math.pi * (.5 + (s - 7) * .0075); x = -X * math.cos(a); z = zr + hh * math.sin(a) ** .85
        torus('BK_Grip', (x, 0., z), .0122, .0019, P['rattan'], rot=(0, math.pi / 2, 0),
              major=12, minor=4, detail=1, grain='x', uvw=.3)
    socket('Socket_Hang', (0., 0., zr + hh + .004))
    return zr + hh + .004


def build_tray(P, aid, V, R):
    rt, H = V['rt'], V['H']; ay = V.get('ay', 1.)
    tone = (.0, .9) if V['age'] < .7 else (.2, 1.)
    pitch = V['pitch']
    # the dished sheet: flat in the middle, turning up steeply near the rim
    zf = lambda x, y: .014 + (H - .03) * min(1., math.hypot(x, y / ay) / rt) ** 5
    w = pitch * (.62 if V.get('open_') else .9)
    BW.grid('BK_Sheet', rt - .006, zf, pitch, P['strip'], R, w=w, h=.0024, shape=(2., 1., ay), twill=V.get('twill', 1), tone=tone, uvw=.6)
    Bd = BW.Body(lambda v: rt - .006, lambda v: H - .014, 2., 1., ay)
    BW.hoop('BK_RimOuter', Bd, 1., 0., P['rim'], out=.004, z=0., k=96, rect=(.02, .0055), R=R, uvw=.5)
    BW.hoop('BK_RimInner', Bd, 1., 0., P['rim'], out=-.0045, z=-.002, k=96, rect=(.018, .005), R=R, uvw=.5)
    zr = H - .014
    n_l = max(10, int(Bd.perimeter(1.) / .09))
    lash = []
    for i in range(n_l):
        if V.get('mend') and .29 < i / n_l < .43: continue   # the mended stretch (its hemp from u = .3 to .42) has no rattan turns
        p0, nn = Bd.at(i / n_l, 1.); T = (Bd.at(i / n_l + .002, 1.)[0] - Bd.at(i / n_l - .002, 1.)[0]).normalized()
        lash.append((Vector((p0.x, p0.y, zr)), (T, math.atan2(T.y, T.x))))
    BW.wraps('BK_Lash', [c for c, _ in lash], [a for _, a in lash], .011, .0016, P['rattan'], turns=2, detail=1, grain='z', uvw=.3)
    if V.get('mend'):
        for k in range(10):
            u = .3 + .12 * k / 9; p0, nn = Bd.at(u, 1.); T = (Bd.at(u + .002, 1.)[0] - Bd.at(u - .002, 1.)[0]).normalized()
            torus('BK_Mend', (p0.x, p0.y, zr), .012, .0019, P['hemp'], rot=(math.pi / 2, 0, math.atan2(T.y, T.x) - math.pi / 2), major=12, minor=4, grain='z', uvw=.3)
    # two cross braces of thicker bamboo under the sheet, so it stands on them (z = 0) and does not sag
    for a in (0., math.pi / 2):
        L = 2 * (rt - .02) * (1 if a == 0 else ay)
        # each brace follows the dished sheet 2.5 mm under its lowest strips (sheet - amp - h/2 - 2.5 mm) all the way out, so it never pokes
        # through where the sheet turns up; the first stands on the ground (z = 0 in the middle), the second thinner, crossing just above the ground
        th, gap = (.0103, .0037) if a == 0 else (.0072, .0052)     # the second's top 1.5 mm under the first's, its foot 1.6 mm up
        pts = []
        for t in [k / 32 for k in range(33)]:
            x, y = math.cos(a) * (t - .5) * L, math.sin(a) * (t - .5) * L
            pts.append(Vector((x, y, zf(x, y) - gap - th / 2)))
        BW.ribbons('BK_Brace', [(pts, [Vector((0, 0, 1))] * 33)], .02, th, P['rim'], R, uvw=.5)
    S['bk'].update(rim_z=zr, top=zr + .006, inner_r=rt - .02, pitch=pitch)
    socket('Socket_Goods', (0., 0., .02))


def note(aid):
    V = VARIANTS[aid]; k = KIND_ZH[V['kind']]
    d = 2 * V['rt']; h = V['H']
    age = '舊而發灰' if V['age'] > .7 else ('新竹、帶青' if V['age'] < .25 else '用過幾年的蜜黃色')
    extra = []
    if V.get('mend'): extra.append('口沿有一段斷了，用一條較灰的竹片和新麻繩補紮')
    if V.get('twill'): extra.append('斜紋編（壓二挑二）')
    if V.get('loops'): extra.append('口沿下兩邊各穿一個麻繩提耳')
    if V.get('open_'): extra.append('疏眼篩（竹片間留縫）')
    if V.get('belly'): extra.append('鼓腹')
    body = {'carry': f'一條彎的竹片提把跨過籃口，兩端插在外壁、用藤條綁住，中段纏藤當握把（提把頂高 {V["H"] + V.get("hh", 0):.2f} m）',
            'round': '敞口大籃', 'tray': '中間平、近口沿翹起的淺盤，底下兩根十字竹撐'}[V['kind']]
    return (f'{k}（口徑約 {d:.2f} m、口沿高 {h:.2f} m，{age}；概念圖 3、6）：竹篾一條一條真的上下交錯編在形狀上（不是貼圖），'
            f'底是十字交錯的竹片；口沿內外兩道扁竹箍夾住、用藤條纏綁，底下一道竹圈墊腳。{body}。' + ('；'.join(extra) + '。' if extra else '') +
            '原點在底部中心（z = 0），Socket_Goods 是 ST01 貨品放進去的位置。')


def register(ASSETS):
    for aid, V in VARIANTS.items():
        full = 'BK01_' + aid
        k = V['kind']; rt = V['rt']; ay = V.get('ay', 1.)
        ext = rt + .03 + (.012 if V.get('belly') else 0.) + V.get('belly', 0.) + (.02 if V.get('loops') else 0.)   # hemp loops stand 4.4 cm out from the wall
        top = V['H'] + V.get('hh', 0.) + .02
        ASSETS[full] = dict(
            zh=f'竹籃：{KIND_ZH[k]} {aid[-1]}', kind='basket', cond='diligent', palette=(lambda aid=aid: palette(aid)), build=(lambda P, aid=aid: build_bk01(P, aid)),
            limit=(2 * ext, 2 * ext * ay + .02, top), tex=1024, ver='v001', box=((-ext, -ext * ay - .01, 0.), (ext, ext * ay + .01, top)),
            ref='BK01/BK01-concept6', slot='A1_QingxiVillage_Basket', minTier='standard', clamp_max=.03, uv_shape='CONVEX',
            atlases={'Main': ['Main', 'Detail_Small']}, hidden_uvw_scale=.25, no_collision=(k == 'tray'),
            origin='bottom centre (z = 0 under the foot hoop or the braces), front -Y; Socket_Goods where ST01 goods sit',
            method='procedural mesh construction (art/source/village-houses-b/bk_baskets.py, bk_weave.py: every split-bamboo strip a flat ribbon '
                   'woven over and under in the geometry, rim hoops, rattan lashing, bent handle); procedural shaders baked to one 1024 atlas (Main), one material',
            reference='art/references/BK01/ (crops of A1_concept_6_homes_lane and A1_concept_3_landmark baskets and sieves)',
            based_on='new piece (work pack 2026-11-28 BK01); bamboo and hemp shaders from mk_mats', note=note(aid))


def basket_checks(aid, check, cfg):
    from ti_core import S as S_
    objs = list(S_['lods'][0].values()); import numpy as np
    xs, ys, zs = [], [], []
    for o in objs:
        M = o.matrix_world
        for vv in o.data.vertices:
            p = M @ vv.co; xs.append(p.x); ys.append(p.y); zs.append(p.z)
    big = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    check('size_0.3_to_0.8_m', .3 - .005 <= big <= .8 + .005, {'largest_dimension_m': round(big, 3)})
    b = S_['bk']
    if b['kind'] != 'tray':
        check('woven_wall_in_geometry', b['stakes'] >= 24 and b['weavers'] >= 6, {'stakes': b['stakes'], 'weavers': b['weavers']})
    else:
        check('woven_sheet_in_geometry', b['pitch'] <= .03, {'strip_pitch_m': b['pitch']})
    return {'largest_dimension_m': round(big, 3), **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in b.items()}}
