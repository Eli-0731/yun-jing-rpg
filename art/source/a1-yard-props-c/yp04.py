"""YP04 stone mortar and wooden pestle (C's 11/28 A1 pack, batch C; a yard corner), on Josh's village-houses-b kit.

Work pack: 0.5 m. Three-view: art/references/YP04/ (cand-3): a squat block of grey granite, roughly rounded with chisel facets, a deep
round bowl in the top, the rim worn smooth, moss and soil at the foot; a pestle about 1 m long with a heavier rounded end, polished in
the middle where it is held, leaning on the mortar.
Origin: the mortar's footprint centre, z = 0 on the ground.
"""
import math, random
from mathutils import Vector, noise
from ti_core import S, leaf_petal, socket, sphere
from cr_parts import set_attr_list
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import vh_wood as vw
import mk_mats as mm
from yc_common import Acc, smooth, nz

V = {}
PESTLE_CHECKS = ((.70, .985, .49, .034), (.14, .47, .65, .049), (.55, .90, .82, .043))


def _granite(old=False):
    light = (.22, .2, .175) if old else (.34, .28, .21)
    dark = (.065, .058, .048) if old else (.085, .072, .058)
    ochre = (.24, .193, .13) if old else (.32, .245, .166)
    m = cm.stone('Mortar_Granite_Old' if old else 'Mortar_Granite', light=light, dark=dark,
                 ochre=ochre, moss=.56 if old else .18, lichen=.65 if old else .20,
                 crack=.8 if old else .56, moss_low_z=.11)
    g = tm.G(m)
    color_in = g.n['OUT_COLOR'].inputs[0]
    color = color_in.links[0].from_socket
    pos, z, _, _ = vw._p(g)
    cut, shoulder, rim = vw._sep(g, g.attr('mortar_surface'))
    mottles = g.noise(pos, 22., 3, .62)
    cool = g.ramp(mottles, [(.26, (.085, .075, .064)), (.76, (.28, .25, .21))])
    color = g.mix(g.math('MULTIPLY', cut, .45), color, cool)
    grains = g.noise(pos, 128., 2, .65)
    coarse = g.noise(pos, 63., 2, .59)
    flecks = g.maprange(g.math('MAXIMUM', grains, coarse), .55, .74)
    flecks = g.math('MULTIPLY', flecks, g.math('ADD', .23, g.math('MULTIPLY', rim, .71)))
    color = g.mix(flecks, color, (.44, .39, .32) if old else (.52, .46, .38))
    pale_grain = g.maprange(g.math('MAXIMUM', coarse, grains), .41, .72, .23, .84)
    color = g.mix(g.math('MULTIPLY', shoulder, pale_grain), color, (.33, .29, .23) if old else (.42, .36, .29))
    damp = g.noise(g.vmath('MULTIPLY', pos, (26., 26., 16.)), 1., 3, .63)
    texture = g.noise(pos, 91., 2, .6)
    reach = g.maprange(damp, .26, .72, .09, .16 if old else .15)
    band = g.maprange(g.math('SUBTRACT', reach, z), 0., .049)
    olive = g.math('MULTIPLY', band, g.maprange(damp, .30, .62, .19, 1.))
    green = g.ramp(texture, [(.22, (.044, .042, .015)), (.53, (.11, .111, .034)), (.80, (.205, .197, .064))])
    color = g.mix(olive, color, green)
    g.link(color, color_in)
    return m


def _pestle_wood():
    m = vw.old_wood('Pestle_Wood', (.142, .066, .024), (.51, .282, .10),
                    weather=(.30, .20, .123), grey=.14, ground_h=0., period=.043, checks=.8, wear=.61)
    g = tm.G(m)
    color_in = g.n['OUT_COLOR'].inputs[0]
    rough_in = g.n['OUT_ROUGH'].inputs[0]
    color = color_in.links[0].from_socket
    pos = g.geo('Position')
    u, v, t = vw._sep(g, g.attr('pestle_section'))
    grain, _ = tm._grain_coords(g)
    streaks = g.noise(g.vmath('MULTIPLY', grain, (10., 123., 123.)), 1., 3, .59)
    base = g.ramp(streaks, [(.23, (.12, .051, .017)), (.51, (.28, .135, .051)), (.78, (.51, .292, .120))])
    color = g.mix(.45, color, base)
    hand = g.math('ADD', t, g.maprange(streaks, 0., 1., -.053, .053))
    grip = g.math('MINIMUM', g.maprange(hand, .465, .520), g.maprange(hand, .665, .613))
    bright = g.ramp(streaks, [(.23, (.32, .161, .052)), (.80, (.66, .416, .179))])
    color = g.mix(g.math('MULTIPLY', grip, .88), color, bright)

    checks = []
    for start, stop, turn, width in PESTLE_CHECKS:
        angle = math.tau * turn
        side = g.math('SUBTRACT', g.math('MULTIPLY', u, math.sin(angle)), g.math('MULTIPLY', v, math.cos(angle)))
        near = g.math('ADD', g.math('MULTIPLY', u, math.cos(angle)), g.math('MULTIPLY', v, math.sin(angle)))
        side = g.math('ADD', side, g.maprange(g.noise(pos, 39., 2, .62), .1, .9, -.037, .037))
        taper = g.math('MINIMUM', g.maprange(t, start, start + .065), g.maprange(t, stop, stop - .055))
        thin = g.math('SUBTRACT', g.math('MULTIPLY', taper, width), g.math('ABSOLUTE', side))
        checks.append(g.math('MULTIPLY', g.maprange(thin, 0., .016), g.maprange(near, .31, .66)))
    end_split = g.maprange(g.math('ABSOLUTE', g.math('ADD', v, g.math('MULTIPLY', u, .33))), .034, .008)
    end_split = g.math('MULTIPLY', end_split, g.math('MULTIPLY', g.maprange(t, .985, .999),
                    g.maprange(g.math('ABSOLUTE', u), .86, .56)))
    check = end_split
    for line in checks:
        check = g.math('MAXIMUM', check, line)
    color = g.mix(g.math('MULTIPLY', check, .9), color, (.049, .019, .006))
    g.link(color, color_in)
    g.link(g.math('ADD', .686, g.math('MULTIPLY', grip, -.278)), rough_in)
    normal = next(n for n in g.n if n.type == 'BSDF_PRINCIPLED').inputs['Normal']
    h = g.math('SUBTRACT', g.math('MULTIPLY', streaks, .37), g.math('MULTIPLY', check, .85))
    g.link(g.bump(h, .69, .0028, normal=normal.links[0].from_socket), normal)
    return m


def palette():
    P = {}
    P['stone'] = _granite()
    P['stone_old'] = _granite(old=True)
    P['pestle'] = _pestle_wood()
    P['dirt'] = mm.soil('Foot_Soil')
    P['rice'] = tm.plain('Husked_Rice', (.6, .55, .42), rough=.6, noise=.6, scale=320., bump=.8)
    P['water'] = tm.plain('Rain_Water', (.03, .035, .03), rough=.08, noise=.2, scale=6.)
    P['leaf'] = cm.weed_leaf('Fallen_Leaf', (.2, .12, .04), (.3, .2, .06), (.25, .22, .08))
    P['grass'] = cm.weed_leaf('Foot_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    P['sprout'] = cm.weed_leaf('Foot_Sprout', (.062, .086, .025), (.18, .224, .061), (.30, .33, .096))
    P['grit'] = tm.plain('Embedded_Grit', (.23, .175, .112), rough=.86, noise=.57, scale=100., bump=.7)
    P['moss'] = cm.moss_tuft('Foot_Moss', soft=True)
    return P


def mortar(P, R, s=1., old=False):
    """Rounded stone blank with shallow planar cuts around the outer wall."""
    Ro, Ht = .29 * s, .5 * s              # outer radius, height
    Ri, D = .205 * s, .27 * s               # bowl radius at the rim, depth
    # profile from the underside centre out, up the wall, over the rim, down the bowl to its centre: (r, z, facet weight)
    prof = [(.003 * s, -.02, 0.), (Ro * .86, -.02, 0.), (Ro * .93, .01, .40), (Ro * .99, .08 * s, .94),
            (Ro * 1.025, .23 * s, 1.), (Ro * 1.055, .36 * s, 1.), (Ro * 1.057, Ht - .061 * s, .95),
            (Ro * 1.047, Ht - .036 * s, .82), (Ro * 1.023, Ht - .017 * s, .56),
            (Ro * .984, Ht - .005 * s, .27), (Ro * .943, Ht + .0005 * s, .14),
            (Ri + .024 * s, Ht + .002 * s, .12), (Ri + .010 * s, Ht - .005 * s, .17),
            (Ri + .002 * s, Ht - .021 * s, .22), (Ri * .995, Ht - .095 * s, .27),
            (Ri * .93, Ht - D * .45, .33), (Ri * .72, Ht - D * .8, .25),
            (Ri * .38, Ht - D * .97, .15), (.003 * s, Ht - D, 0.)]
    rings = []
    for p, q in zip(prof, prof[1:]):
        span = math.hypot(q[0] - p[0], q[1] - p[1])
        working_wall = max(p[2], q[2]) > .5
        subdivisions = max(1, math.ceil(span / ((.011 if working_wall else .023) * s)))
        for j in range(subdivisions):
            t = j / subdivisions
            rings.append(tuple(a + (b - a) * t for a, b in zip(p, q)))
    rings.append(prof[-1])

    # Angled cuts of varying width and height leave steep shoulders between the quieter faces.
    cuts = (
        (.09, .348, .16, .067, .264, .12), (.66, .398, .18, .052, .266, -.21),
        (1.38, .347, .15, .051, .267, .19), (1.94, .426, .16, .045, .270, .12),
        (2.52, .380, .16, .059, .266, -.11), (3.06, .288, .19, .066, .257, .15),
        (3.63, .399, .17, .057, .265, -.18), (4.13, .347, .18, .057, .262, -.12),
        (4.76, .411, .19, .055, .263, .18), (5.36, .349, .16, .067, .264, .18),
        (5.96, .415, .14, .051, .270, -.22),
        (.55, .198, .23, .056, .254, .16), (2.12, .234, .20, .065, .254, -.16),
        (3.88, .208, .20, .064, .252, .09), (4.51, .254, .20, .060, .251, .19),
        (5.69, .202, .21, .065, .252, -.14),
    )
    sd = R.uniform(0, 50)
    surface, planes = [], []

    def fn(u, v):
        i = round(v * (len(rings) - 1))
        r, z, w = rings[i]
        a = (u + .33 * (i % 2) / sides) * math.tau
        c, sn = math.cos(a), math.sin(a)
        q = Vector((c * 2.2 + sd, sn * 2.2, z / s * 5.))
        lump = s * (.022 * noise.noise(q * .8) + .007 * noise.noise(q * 3.1))
        r += w * lump
        cut, shoulder, plane_id = 0., 0., -1
        if r > Ro * .955 and .11 < z / s < .49:
            for k, (a0, z0, half_arc, half_height, offset, slope) in enumerate(cuts):
                da = (a - a0 + math.pi) % math.tau - math.pi
                dz = z / s - z0
                ua = (da + dz * (1.3 if k % 2 else 2.05)) / half_arc
                vz = dz / half_height
                extent = max(abs(.91 * ua + .31 * vz), abs(.43 * ua - .95 * vz), abs(.53 * ua + .72 * vz))
                if extent >= 1.17:
                    continue
                plane = s * (offset + .003 + slope * dz) / math.cos(da)
                amount = max(0., r - plane)
                fit = 1. - smooth(.60, 1.17, extent)
                recess = min(amount, .05 * s * fit)
                r -= recess
                cut = max(cut, smooth(.0015 * s, .010 * s, recess))
                edge = smooth(.001 * s, .005 * s, recess) * smooth(.49, .89, extent)
                shoulder = max(shoulder, edge * (1. - smooth(.93, 1.16, extent)))
                if recess > .003 * s and recess == amount:
                    plane_id = k
        rim = smooth(Ht - .043 * s, Ht - .008 * s, z)
        if rim:
            z += .004 * s * noise.noise(q * 1.3) * rim
            for a0, width, depth in ((.75, .16, .010), (2.58, .16, .012), (4.32, .176, .018)):
                da = abs((a - a0 + math.pi) % math.tau - math.pi)
                chip = max(0., 1. - da / width)
                z -= (depth + (.002 if old else 0.)) * s * chip * rim
                shoulder = max(shoulder, .7 * chip * rim)
        if old and z > .05:
            r -= .004 * s * w * smooth(.3, .8, noise.noise(q * 2.) + .5)
        surface.append((cut, shoulder, rim))
        planes.append(plane_id)
        return (c * r, sn * r, z)
    sides = 112
    a = Acc(); a.grid(fn, sides, len(rings) - 1, closed_u=True)
    a.F.extend((tuple(reversed(range(sides))), tuple(range(len(a.V) - sides, len(a.V)))))
    o = a.build('Mortar', P['stone_old'] if old else P['stone'], group='Main', grain='z')
    for face in o.data.polygons:
        plane = planes[face.vertices[0]]
        if plane >= 0 and all(planes[i] == plane for i in face.vertices):
            face.use_smooth = False
    set_attr_list(o, 'mortar_surface', surface)
    V['mortar'] = dict(Ro=Ro, Ht=Ht, Ri=Ri, D=D)
    return o


def pestle(P, R, foot, top, L_bulb=.33, r=.046, rb=.1067):
    """A turned wooden pestle from foot (the heavy end) to top: a bulb, a long shaft swelling slightly, a rounded top."""
    A, B = Vector(foot), Vector(top); ax = (B - A); L = ax.length; ax.normalize()
    pts, rad = [], []
    for k in range(43):
        t = k / 42; d = t * L
        if d < L_bulb * .48:
            rr = rb * math.sin(math.pi / 2 * (.28 + .72 * d / (L_bulb * .48)))
        elif d < L_bulb:
            rr = rb - (rb - r) * smooth(L_bulb * .48, L_bulb, d)
        else:
            rr = r * (1 + .09 * math.sin(math.pi * (d - L_bulb) / (L - L_bulb)))
        rr *= 1. - .24 * smooth(.969, 1., t)
        pts.append(A + ax * d); rad.append(rr)
    pts[0] = A + ax * .004; rad[0] = rb * .45
    sides = 40
    a = Acc(); a.tube(pts, rad, sides=sides)
    section = []
    for i, (u, t, _) in enumerate(a.C):
        angle = u * math.tau
        center = pts[i // sides]
        relief = .0016 * math.sin(5. * angle + t * 8.) + .00065 * math.sin(11. * angle - t * 12.)
        for start, stop, turn, _ in PESTLE_CHECKS:
            dist = abs((u - turn + .5) % 1. - .5)
            length = smooth(start, start + .065, t) * smooth(stop, stop - .055, t)
            relief -= .0018 * length * (1. - smooth(.002, .023, dist))
        outward = (Vector(a.V[i]) - center).normalized()
        a.V[i] = tuple(Vector(a.V[i]) + outward * relief)
        section.append((math.cos(angle), math.sin(angle), t))
    o = a.build('Pestle', P['pestle'], grain=tuple(ax), group='Main')
    set_attr_list(o, 'pestle_section', section)
    return o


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
        leaf_petal('Fallen_Leaf', tuple(c - d * .025), tuple(c + d * .03), .014, P['leaf'], lift=.1, group='Main', detail=1)


def foot(P, R, old):
    """A broken skirt of packed dirt and moss hugging the base, low broad weeds tucked into it."""
    m = V['mortar']; Ro = m['Ro']
    a = Acc()
    def edge(c, sn):
        return Ro + .025 + .012 * nz(c * 7., sn * 7., 4.)

    def fn(u, v):
        ang = u * math.tau; c, sn = math.cos(ang), math.sin(ang)
        h = max(0., .5 + nz(c * 2.5, sn * 2.5, 11.)) * (1 - v) ** 1.6
        r = Ro * .91 * (1 - v) + edge(c, sn) * v
        return (c * r, sn * r, .001 + .042 * h)
    a.grid(fn, 64, 4, closed_u=True, flip=True)
    a.build('Foot_Dirt', P['dirt'], group='Main', detail=1)
    for k in range(22):
        ang = math.tau * (k + R.uniform(-.32, .32)) / 22
        c, sn = math.cos(ang), math.sin(ang)
        r = edge(c, sn) - R.uniform(.006, .019)
        size = R.uniform(.0045, .011)
        sphere('Embedded_Grit', (r * c, r * sn, .005 + size * .15), size, P['grit'],
               scale=(1., .75, .43), seg=6, ring=4, group='Main', detail=1)
    for i, ang in enumerate((3.83, 4.05, 5.26, 5.53)):
        c, sn = math.cos(ang), math.sin(ang)
        r = edge(c, sn) - .014 - .010 * (i % 2)
        root = Vector((r * c, r * sn, .008))
        for j in range(3 + i % 2):
            turn = ang + (j - 1.25) * .86 + R.uniform(-.23, .23)
            stem = Vector((math.cos(turn), math.sin(turn), 0.))
            tip = root + stem * R.uniform(.026, .043) + Vector((0., 0., R.uniform(.024, .062)))
            leaf_petal('Foot_Sprout', tuple(root), tuple(tip), R.uniform(.012, .024),
                       P['sprout'], lift=.55, group='Main', detail=1)
    for k in range(5 if old else 4):
        ang = R.uniform(0, math.tau); r = Ro + R.uniform(0., .014)
        FP.grass_tuft('Foot_Grass', (r * math.cos(ang), r * math.sin(ang), .004), R.randint(3, 5), R.uniform(.034, .065), P['grass'], R, lean=.58, detail=2, spread=.018)
    for k in range(4 if old else 3):
        ang = R.uniform(0, math.tau)
        FP.moss_patch('Foot_Moss', (Ro * 1.02 * math.cos(ang), Ro * 1.02 * math.sin(ang), .03 + .015 * k), (math.cos(ang), math.sin(ang), 0), .08 * (1.3 if old else 1),
                      P['moss'], seed=R.randrange(99), detail=1)


VAR = {1: ('MortarPestle', '石臼與木杵（照三視圖）', 1.), 2: ('MortarRice', '石臼（舂米中）', 1.), 3: ('MortarOld', '舊石臼（積雨水）', 1.), 4: ('MortarLarge', '大石臼與長杵', 1.2)}


def build_for(var):
    def build(P):
        V.clear(); R = random.Random(f'YP04_{var:02d}')
        name, zh, s = VAR[var]
        mortar(P, R, s, old=var == 3)
        m = V['mortar']
        if var == 1:      # leaning on the mortar's right side, bulb on the ground
            pestle(P, R, (m['Ro'] + .21, -.1, .0), (m['Ro'] - .12, -.03, 1.06), r=.052, rb=.118)
        elif var == 2:    # standing in the bowl, leaning on the rim
            rice(P, R)
            pestle(P, R, (0., 0., m['Ht'] - m['D'] * .45 + .02), (.27, .08, 1.15))
        elif var == 3:
            rain(P, R)
        else:
            pestle(P, R, (m['Ro'] + .2, .02, .0), (m['Ro'] - .06, .04, 1.36), L_bulb=.35, r=.044, rb=.099)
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
    rim = cast((-.235 * s, 0., 3.), (0, 0, -1)); bowl = cast((-.07, -.06, 3.), (0, 0, -1))   # off the pestle, which leans out toward +x
    rz = round(rim[0].z, 3) if rim else None; bz = round(bowl[0].z, 3) if bowl else None
    check('mortar_height_and_bowl', rz is not None and abs(rz - .5 * s) < .04 and bz is not None and bz < rz - .05,
          {'rim_z_m': rz, 'design_m': .5 * s, 'first_hit_in_the_bowl_z_m': bz, 'note': 'the bowl probe may land on rice / rain water / the pestle'})
    return {'mortar_height_m': .5 * s}


NOTES = {
    1: '石臼與木杵（照三視圖 YP04-cand-3）：灰色花崗岩鑿成的矮圓柱，高 0.5 m、寬約 0.57 m，表面有約 6–10 cm 的鑿面，圓口沿最深崩口約 18 mm，臼深約 0.27 m；底緣有 8–12 cm 的橄欖色斑、貼邊泥土、碎礫和闊葉嫩芽。木杵約 1.1 m，杵身粗約 9–10 cm，圓頭直徑約 21 cm、著地，中央約 18 cm 的握段磨亮，斜靠在臼的右邊。',
    2: '石臼舂米中：臼裡有米，圓頭直徑約 21 cm 的木杵插在臼裡、靠在口沿上。',
    3: '舊石臼：沒有杵，青苔和地衣多、口沿磨得更凹，臼底積了雨水和幾片落葉。',
    4: '大石臼與長杵：臼放大 1.2 倍（高 0.6 m），木杵長約 1.4 m、圓頭直徑約 20 cm，靠在臼邊。',
}


def register(ASSETS):
    common = dict(kind='yp04', palette=palette, tex=1024, ver='v001', ref='YP04/YP04-cand-3', slot='A1_QingxiVillage_Mortar', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin="the mortar's footprint centre, z = 0 on the ground",
                  based_on='three-view YP04 (cand-3); materials (cr_mats stone, vh_wood) from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp04.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh, s) in VAR.items():
        ASSETS[f'YP04_{var:02d}_{name}'] = dict(common, zh=zh, build=build_for(var), box=((-.45 * s, -.4 * s, 0.), (.55 * s, .4 * s, 1.5)), limit=(1. * s, .8 * s, 1.5),
                                                 note=NOTES[var])
