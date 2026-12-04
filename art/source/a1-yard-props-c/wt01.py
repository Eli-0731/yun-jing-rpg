"""WT01 creekside washing stone (C's 11/28 A1 pack, batch C; the creek side), on Josh's village-houses-b kit.

Work pack: 1.5 x 1 m; one big flat stone by the creek with a washboard and a wooden basin on it. Three-view: art/references/WT01/ (cand-1):
a flat grey river stone about 0.35 m thick, an irregular outline, a few big oblique flat faces on the sides, its top worn flat, lighter and wet where the washing is done; a ridged washboard on one end, a
staved basin with two split-bamboo hoops holding grey-blue cloth, a wooden beating paddle beside it; the lower half darker and damp with
moss, small pebbles round the foot.
Origin: footprint centre, z = 0 on the bank; long axis X; -Y faces the water.
"""
import math, random
from mathutils import Vector
from ti_core import S, cyl, socket
from cr_parts import rbox, between, set_attr_list, _sharp
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
import vh_wood as vw
from yc_common import Acc, tub, cloth_heap, nz, smooth

SL, SW, SH = 1.5, 1.0, .35       # stone length, width, height above the bank
V = {}


def palette():
    P = {}
    P['stone'] = wash_stone_mat()
    P['pebble'] = cm.stone('Bank_Pebble', light=(.15, .14, .125), dark=(.06, .058, .05), ochre=(.17, .15, .11), moss=.6, wet_z=.03)
    P['board'] = vw.old_wood('Washboard_Wood', (.085, .034, .012), (.34, .155, .058), weather=(.22, .16, .1), grey=.05, ground_h=0., checks=.5, wear=.7, sheen=.3)
    P['tub'] = vw.old_wood('Basin_Staves', (.22, .11, .045), (.6, .35, .15), weather=(.24, .18, .12), grey=.15, ground_h=.04, checks=.7, wear=.6, period=.03)
    P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.2, .12, .03), straw=(.42, .25, .05))
    P['cloth'] = mm.cloth('Wet_Cloth', (.06, .07, .09), dirt=.25, coarse=1.4)
    P['cloth2'] = mm.cloth('Wet_Cloth_Grey', (.13, .125, .11), dirt=.4, coarse=1.4)
    P['paddle'] = vw.old_wood('Paddle_Wood', (.09, .036, .013), (.36, .165, .062), weather=(.22, .16, .1), grey=.06, ground_h=0., wear=.8, sheen=.4)
    P['pod'] = tm.plain('Soap_Pod', (.09, .045, .02), rough=.35, noise=.4, scale=40.)
    P['moss'] = cm.moss_tuft('Stone_Moss', soft=True)
    P['grass'] = cm.weed_leaf('Bank_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    return P


def wash_stone_mat():
    """The kit's river stone, with the washing place in the middle of the top (attribute 'wash', x) rubbed lighter over the years and
    wet: smooth and glossy, thin sheets of water lying on it a little darker."""
    m = cm.stone('Washing_Stone', light=(.27, .23, .18), dark=(.075, .065, .055), ochre=(.34, .25, .14), moss=1.2, lichen=.4, crack=.45,
                 wet_z=.16, moss_low_z=.16, wear='wash', polish=(.5, .47, .42))
    g = tm.G(m)
    color_in = g.n['OUT_COLOR'].inputs[0]; rough_in = g.n['OUT_ROUGH'].inputs[0]
    color = color_in.links[0].from_socket; rough = rough_in.links[0].from_socket
    pos = g.geo('Position')
    wash, _, _ = vw._sep(g, g.attr('wash'))
    sheets = g.maprange(g.noise(g.vmath('MULTIPLY', pos, (1., 1.6, 1.)), 3.4, 3, .62), .45, .5)      # water lying in thin sheets
    wet = g.math('MULTIPLY', wash, g.math('ADD', .5, g.math('MULTIPLY', sheets, .5)))
    color = g.mix(g.math('MULTIPLY', wash, .2), color, (.48, .46, .42))
    color = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', wash, sheets), .78), color, (.085, .09, .088))
    # a few runs where the water goes over the edge on the creek side (-Y) and down the face
    sp = g.node('ShaderNodeSeparateXYZ'); g.link(pos, sp.inputs[0])
    front = g.math('MULTIPLY', g.maprange(sp.outputs['Y'], -.22, -.36), g.math('MULTIPLY', g.maprange(sp.outputs['X'], -.55, -.3), g.maprange(sp.outputs['X'], .45, .2)))
    runs = g.maprange(g.noise(g.vmath('MULTIPLY', pos, (9., 9., .5)), 1., 2, .55), .52, .6)
    runs = g.math('MULTIPLY', g.math('MULTIPLY', front, runs), g.maprange(sp.outputs['Z'], .1, .3))
    color = g.mix(g.math('MULTIPLY', runs, .7), color, (.07, .07, .065))
    wet = g.math('MAXIMUM', wet, g.math('MULTIPLY', runs, .8))
    rough = g.math('ADD', g.math('MULTIPLY', rough, g.math('SUBTRACT', 1., wet)), g.math('MULTIPLY', wet, .06))
    g.link(color, color_in); g.link(rough, rough_in)
    return m


# big flat breaks on the sides (three-view WT01): (direction round the outline, how far the face leans back from upright (+ faces up,
# - faces down), how deep it cuts in at its edge, which edge: 'top' bevels the top edge, 'foot' undercuts the bulge near the ground)
CUTS = ((.28, .55, .055, 'top'), (1.2, .38, .035, 'top'), (2.35, .62, .05, 'top'), (3.55, -.42, .045, 'foot'), (4.3, .5, .06, 'top'),
        (5.05, .32, .04, 'top'), (5.75, -.35, .04, 'foot'), (1.75, -.3, .03, 'foot'))
# quieter broken faces down the sides: (direction, lean, depth at mid-height)
FACES = ((.75, .1, .022), (2.0, -.05, .02), (2.9, .14, .026), (3.9, .06, .02), (4.75, -.08, .024), (5.45, .12, .018))


def outline(phi):
    """Footprint scale along direction phi (normalised coordinates, x by SL / 2, y by SW / 2): a rounded, squarish river-stone
    outline, uneven in a few long swells, no bumps."""
    c, s_ = abs(math.cos(phi)), abs(math.sin(phi)); n = 2.6
    return (c ** n + s_ ** n) ** (-1 / n) * (1 + .05 * math.sin(2 * phi + .7) + .035 * math.sin(3 * phi + 2.1) + .018 * math.sin(5 * phi + .4))


def stone(P, R):
    """A flat river stone (three-view WT01): an irregular rounded outline about 1.5 x 1 m, 0.35 m high; the top worn flat (dished a
    little where it is rubbed), its edge rounded; the sides broken by a few big oblique flat faces. The washing place in the middle
    of the top carries 'wash' (lighter, wet)."""
    A, B = SL / 2, SW / 2
    # profile from the underside centre out to the foot, up the side, over the worn edge, in across the top: (scale, z)
    prof = [(.006, 0.), (.55, 0.), (.95, 0.), (.975, .025), (1., .075), (.995, .14), (.975, .21), (.955, .26), (.935, .3),
            (.912, .325), (.885, .34), (.855, SH - .002), (.8, SH), (.62, SH), (.4, SH), (.18, SH), (.006, SH)]
    rings = []
    for p, q in zip(prof, prof[1:]):
        span = math.hypot((q[0] - p[0]) * A, q[1] - p[1])
        k = max(1, math.ceil(span / ((.06 if p[1] else .3) if p[1] == q[1] else .018)))     # the top coarser, the hidden underside one step
        rings.extend((p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k) for j in range(k))
    rings.append(prof[-1])
    planes = []
    def at(phi, sc, z):
        k = outline(phi) * sc
        return Vector((A * k * math.cos(phi), B * k * math.sin(phi), z))
    def out_dir(phi):
        e = Vector((math.cos(phi) / A, math.sin(phi) / B, 0.)); return e.normalized()
    for phi, lean, depth, where in CUTS:
        o = out_dir(phi); n = (o * math.cos(lean) + Vector((0., 0., math.sin(lean)))).normalized()
        e = at(phi, .912, .325) if where == 'top' else at(phi, 1., .075)
        planes.append((n, n.dot(e) - depth))
    for phi, lean, depth in FACES:
        o = out_dir(phi); n = (o * math.cos(lean) + Vector((0., 0., math.sin(lean)))).normalized()
        planes.append((n, n.dot(at(phi, .99, .17)) - depth))
    sd = R.uniform(0, 50)

    def fn(u, v):
        i = round(v * (len(rings) - 1)); sc, z = rings[i]
        phi = u * math.tau
        q = at(phi, sc, z)
        if 0. < z < SH - .001:          # the sides: a slow unevenness, a centimetre at most
            k = 1 + .01 * nz(math.cos(phi) * 1.3 + sd, math.sin(phi) * 1.3, z * 3.); q.x *= k; q.y *= k
        if z >= SH - .002:
            q.z = top_z(q.x, q.y) + .0015 * nz(q.x * 6. + sd, q.y * 6.) - (SH - z)
        for n, d in planes:
            ex = q.dot(n) - d
            if ex > 0.: q -= n * ex
        q.z = max(q.z, 0.)
        return tuple(q)
    sides = 176
    a = Acc(); a.grid(fn, sides, len(rings) - 1, closed_u=True)
    a.F.extend((tuple(reversed(range(sides))), tuple(range(len(a.V) - sides, len(a.V)))))
    o = a.build('Washing_Stone', P['stone'], group='Main', grain='x', recalc=True)
    wash = []
    for vtx in o.data.vertices:
        x, y, z = vtx.co
        zone = 1. - smooth(.55, 1.05, math.hypot((x + .05) / .52, (y + .04) / .33))
        wash.append((zone * smooth(SH - .03, SH - .008, z), 0., 0.))
    set_attr_list(o, 'wash', wash)
    _sharp(o.data, 24)
    for k in range(14):
        a_ = R.uniform(0, math.tau); rx, ry = SL / 2 + R.uniform(.0, .1), SW / 2 + R.uniform(.0, .1)
        FP.pebble('Bank_Pebble', (rx * math.cos(a_), ry * math.sin(a_), .0), R.uniform(.035, .075), P['pebble'], seed=R.randrange(999), flat=.5, seg=10, ring=6,
                  group='Detail_Small', detail=1)
    for k in range(5):
        a_ = R.uniform(0, math.tau)
        FP.moss_patch('Stone_Moss', (SL / 2 * .97 * math.cos(a_), SW / 2 * .97 * math.sin(a_), .1), (math.cos(a_), math.sin(a_), 0), .1, P['moss'], seed=R.randrange(99),
                      detail=1, snap_each=True)
    for k in range(10):
        a_ = R.uniform(0, math.tau); rx, ry = SL / 2 + .05, SW / 2 + .05
        FP.grass_tuft('Bank_Grass', (rx * math.cos(a_), ry * math.sin(a_), 0.), R.randint(4, 7), R.uniform(.1, .2), P['grass'], R, lean=.45, detail=2, spread=.03)
    V['stone'] = o
    return o


def top_z(x, y):
    return SH - .012 * max(0., 1 - (x / (SL * .42)) ** 2 - (y / (SW * .4)) ** 2)


def washboard(P, R, c, yaw=0., lean=None):
    """A board 0.56 x 0.3 m with 14 rounded ridges carved across it between a plain head and foot."""
    Lb, Wb, T = .6, .32, .038
    def warp(q):            # q is the board's local vertex (u along its length): ridges across it between a plain head and foot
        if q.z > 0 and abs(q.x) < Lb / 2 - .07 and abs(q.y) < Wb / 2 - .012:
            c = .5 + .5 * math.cos((q.x + Lb / 2) / .04 * math.tau)      # rounded crests, narrow troughs
            q.z += .022 * min(1., 1.6 * c) ** .7
    if lean is None:
        x, y = c
        tilt = math.radians(13)      # its head propped up on a pebble, the foot on the stone
        rbox('Washboard', (x, y, top_z(x, y) + T / 2 + Lb / 2 * math.sin(tilt) - .004), (Lb, Wb, T), P['board'], r=.006, amp=.001, chips=1, seed=21, div=.0075, rot=(0, -tilt, yaw), warp=warp,
             group='Main')
    else:   # stood on its foot on the bank, leaning back (+Y) against the stone's water side, the ridged face toward the water
        from mathutils import Matrix
        x, y0 = c
        Ld = Vector((0, math.sin(lean), math.cos(lean))); Wd = Vector((-1, 0, 0)); N = Ld.cross(Wd)
        e = Matrix((Ld, Wd, N)).transposed().to_euler()
        ctr = Vector((x, y0, .0)) + Ld * (Lb / 2) + N * (T / 2)
        rbox('Washboard', tuple(ctr), (Lb, Wb, T), P['board'], r=.006, amp=.001, chips=1, seed=21, div=.0075, rot=tuple(e), warp=warp, group='Main')


def basin_cloth(P, c):
    """Three heavy twisted folds of wet cloth heaped in the basin over a low pile, the back one just above the rim."""
    x, y, z = c
    z += .08
    cloth_heap('Basin_Cloth', (x, y, z + .1), .2, .07, P['cloth'], seed=2.)
    for k, (p0, p1, p2, zz, rr) in enumerate((((-.15, -.07), (0., -.11), (.15, -.06), .155, .042), ((-.14, .02), (0., .0), (.14, .05), .19, .046),
                                              ((-.12, .1), (.0, .13), (.13, .08), .215, .04))):
        pts = [Vector((x + p0[0], y + p0[1], z + zz - .03)), Vector((x + p1[0], y + p1[1], z + zz + .01)), Vector((x + p2[0], y + p2[1], z + zz - .025))]
        acc = Acc(); acc.tube(pts, [rr * .95, rr * 1.2, rr * .9], sides=10)
        o = acc.build('Basin_Cloth_Fold', P['cloth'], group='Main', detail=0)


def paddle(P, c, yaw):
    """Laundry beating paddle: a flat blade 0.26 m long, a round handle 0.14 m."""
    x, y = c; z = top_z(x, y)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    b = Vector((x, y, z + .011))
    rbox('Paddle_Blade', tuple(b), (.32, .178, .028), P['paddle'], r=.026, amp=.001, seed=31, div=.03, rot=(0, 0, yaw), group='Main')
    h0 = b + d * .1 + Vector((0, 0, .003)); h1 = b + d * .36 + Vector((0, 0, .008))
    acc = Acc(); acc.tube([h0, b + d * .14 + Vector((0, 0, .004)), h0 + (h1 - h0) * .6, h1 - d * .014, h1], [.03, .016, .016, .028, .016], sides=10); acc.build('Paddle_Handle', P['paddle'], group='Main', grain=tuple(d))


def soap_pods(P, R, c):
    x, y = c; z = top_z(x, y)
    for k in range(5):
        a = R.uniform(0, math.tau); d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((x + R.uniform(-.04, .04), y + R.uniform(-.04, .04), z + .006 + .008 * (k > 2)))
        acc = Acc(); acc.tube([p - d * .07, p - d * .02 + Vector((0, 0, .003)), p + d * .03, p + d * .07], [.004, .011, .011, .004], sides=6)
        acc.build('Soap_Pod', P['pod'], group='Main', detail=1)


def wrung(P, R, c, yaw, n=3):
    """Wrung-out cloths: twisted rolls lying side by side."""
    x, y = c
    for k in range(n):
        d = Vector((math.cos(yaw), math.sin(yaw), 0)); sd = Vector((-d.y, d.x, 0))
        p = Vector((x, y, 0)) + sd * (k - (n - 1) / 2) * .075
        z = top_z(p.x, p.y)
        pts = [p - d * .2 + Vector((0, 0, z + .022)), p - d * .07 + Vector((0, 0, z + .028)), p + d * .07 + Vector((0, 0, z + .026)), p + d * .2 + Vector((0, 0, z + .02))]
        acc = Acc(); acc.tube(pts, [.016, .027, .026, .015], sides=9)
        acc.build('Wrung_Cloth', P['cloth'] if k % 2 == 0 else P['cloth2'], group='Main', detail=1)


def lean_foot(x, half, lean):
    """Where on the bank (y) a board standing at x, half as wide, leaning back by lean, must stand so its back just rests on the
    stone's water side."""
    o = V['stone']; t = math.tan(lean)
    return min(v.co.y - v.co.z * t for v in o.data.vertices if abs(v.co.x - x) < half and v.co.y < 0.) - .003


def build_for(var):
    def build(P):
        V.clear(); R = random.Random(f'WT01_{var:02d}')
        stone(P, R)
        if var == 1:
            washboard(P, R, (-.45, .0), yaw=math.radians(76))
            zt = top_z(.15, .1)
            t = tub('Washing_Basin', (.15, .1, zt), .25, .3, P['tub'], P['hoop'], staves=18, seed=5, band=.027, overlap=-math.pi / 2 - .1, xtie=True)
            basin_cloth(P, (.15, .1, zt))
            paddle(P, (.4, -.27), math.radians(30))
        else:
            lean = math.radians(21)
            washboard(P, R, (-.2, lean_foot(-.2, .16, lean)), lean=lean)
            paddle(P, (-.35, .12), math.radians(-15))
            soap_pods(P, R, (.45, -.25))
            wrung(P, R, (.2, .12), math.radians(80), 3)
        socket('Socket_WaterSide', (0., -SW / 2, 0.), rot=(0, 0, math.pi))
        Vv, F = [], []
        FP.hull_loft(Vv, F, [[(-SL / 2 + .05, -SW / 2 + .05, z), (SL / 2 - .05, -SW / 2 + .05, z), (SL / 2 - .05, SW / 2 - .05, z), (-SL / 2 + .05, SW / 2 - .05, z)]
                             for z in (0., SH)])
        S['collision_mesh'] = (Vv, F)
        S['prop'] = dict(kind='wt01')
    return build


def checks(aid, check, cfg):
    from vl_checks import _bvh
    objs = [o for g, o in S['lods'][0].items() if not g.startswith('Detail_')]
    cast = _bvh(objs)
    hits = [cast((x, y, 3.), (0, 0, -1)) for x, y in ((-.2, -.3), (.5, .2), (.45, -.25))]   # on the top, inside the rounded edge
    zs = [round(h[0].z, 3) if h else None for h in hits]
    check('stone_top_0p35', all(z is not None and abs(z - SH) < .04 for z in zs), {'top_z_m': zs, 'design_m': SH, 'probes': 'three points on the top inside the rounded edge (clear of the board, basin and paddle)'})
    return {'stone_top_m': SH}


NOTES = {
    1: '洗衣石台（照三視圖 WT01-cand-1）：溪邊一塊約 1.5 × 1 m、高約 0.35 m 的扁平天然河石，輪廓不規則，頂面磨平、中間略凹，側面有幾個斜切的大平面；中間洗衣的地方磨得較亮、有水跡較濕，下半濕深、帶苔，底邊小石和草；'
       '左端縱放一塊刻了深橫槽的搓衣板，中間一個兩道扁竹箍的木盆裝著三摺灰藍色濕布，右前方一支寬板搗衣棒。',
    2: '洗衣石台（洗完）：同一塊石頭；搓衣板立著靠在水那一面，石上攤著三捲擰乾的布、一支搗衣棒和幾個皂角。',
}


def register(ASSETS):
    common = dict(kind='wt01', palette=palette, tex=1024, ver='v001', ref='WT01/WT01-cand-1', slot='A1_QingxiVillage_WashingStone', minTier='standard', clamp_max=.075,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin='footprint centre, z = 0 on the bank; -Y faces the water',
                  based_on='three-view WT01 (cand-1); materials (cr_mats stone, vh_wood, mk_mats bamboo) from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/wt01.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    ASSETS['WT01_01_WashingStone'] = dict(common, zh='洗衣石台', build=build_for(1), box=((-.9, -.65, 0.), (.9, .65, .8)), limit=(1.8, 1.3, .8), note=NOTES[1])
    ASSETS['WT01_02_WashingStoneDone'] = dict(common, zh='洗衣石台（洗完）', build=build_for(2), box=((-.9, -.75, 0.), (.9, .65, .7)), limit=(1.8, 1.4, .7), note=NOTES[2])
