"""WT01 creekside washing stone (C's 11/28 A1 pack, batch C; the creek side), on Josh's village-houses-b kit.

Work pack: 1.5 x 1 m; one big flat stone by the creek with a washboard and a wooden basin on it. Three-view: art/references/WT01/ (cand-1):
a flat grey stone slab about 0.35 m thick, an irregular outline, rough broken sides (wide fracture faces in ledges, a few big oblique breaks), its top worn flat, lighter and wet where the washing is done; a ridged washboard on one end, a
staved basin with two split-bamboo hoops holding grey-blue cloth, a wooden beating paddle beside it; the lower half darker and damp with
moss, small pebbles round the foot.
Origin: footprint centre, z = 0 on the bank; long axis X; -Y faces the water.
"""
import math, random, bisect
from mathutils import Vector
from ti_core import S, cyl, socket
from cr_parts import rbox, between, set_attr_list
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
import vh_wood as vw
from yc_common import Acc, tub, cloth_heap, nz, smooth, stone_grain, photo_stone, flakes, facet_shell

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
    m = cm.stone('Washing_Stone', light=(.27, .23, .18), dark=(.075, .065, .055), ochre=(.34, .25, .14), moss=1.2, lichen=.4, crack=.25,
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
    tone = g.attr('rock_tone', out='Fac')            # each fracture face a little paler or darker (fresh break / weathered)
    color = g.mix(g.math('MULTIPLY', g.maprange(tone, .62, 1.), .45), color_in.links[0].from_socket, (.09, .085, .075))
    color = g.mix(g.math('MULTIPLY', g.maprange(tone, .34, 0.), .3), color, (.4, .38, .34))
    g.link(color, color_in)
    stone_grain(m, (.04, .038, .034), (.46, .44, .4), amount=.4, size=1.1)        # close up: specks, fine pits, a grainy bump
    # photo-scanned flat grey river rock (ambientCG Rock020, CC0): the real light / dark, relief and roughness of a river stone
    photo_stone(m, 'Rock020', .9, contrast=1.05, bump=.8, bump_dist=.006, edge_dim=.8, ground=.6, sat=.6)
    # v002 (core polish for #157): warmer brown-grey like the three-view, moss climbing the lower half of the sides in streaks,
    # and the washing place in the middle of the top clearly wet (darker, glossy)
    g = tm.G(m)
    color_in = g.n['OUT_COLOR'].inputs[0]; rough_in = g.n['OUT_ROUGH'].inputs[0]
    color = color_in.links[0].from_socket; rough = rough_in.links[0].from_socket
    pos = g.geo('Position'); sp = g.node('ShaderNodeSeparateXYZ'); g.link(pos, sp.inputs[0]); z = sp.outputs['Z']
    color = g.vmath('MULTIPLY', color, (1.1, 1.0, .84))
    streak = g.noise(g.vmath('MULTIPLY', pos, (7., 7., 2.2)), 1., 3, .6)
    reach = g.maprange(streak, .3, .7, .12, .36)      # v003
    moss = g.math('MULTIPLY', g.maprange(g.math('SUBTRACT', reach, z), 0., .07), g.maprange(g.noise(pos, 14., 3, .6), .3, .6, .85, 1.))
    green = g.ramp(g.noise(pos, 60., 2, .6), [(.25, (.07, .09, .02)), (.55, (.17, .21, .05)), (.85, (.32, .34, .09))])
    color = g.mix(moss, color, green)
    # the wet patch: on the top, an ellipse from in front of the basin to the middle (the 'wash' attribute stays in the base layer)
    ex = g.math('DIVIDE', g.math('SUBTRACT', sp.outputs['X'], -.02), .52); ey = g.math('DIVIDE', g.math('SUBTRACT', sp.outputs['Y'], -.1), .32)
    ell = g.math('ADD', g.math('MULTIPLY', ex, ex), g.math('MULTIPLY', ey, ey))
    edge = g.math('ADD', ell, g.maprange(g.noise(pos, 3.5, 3, .6), .3, .7, -.35, .35))
    wet = g.math('MULTIPLY', g.maprange(edge, 1., .55), g.maprange(z, SH - .05, SH - .015))
    wet = g.math('MULTIPLY', wet, g.maprange(g.noise(g.vmath('MULTIPLY', pos, (1., 1.6, 1.)), 5., 3, .62), .38, .5, .45, 1.))   # thin sheets
    color = g.mix(g.math('MULTIPLY', wet, .95), color, g.vmath('MULTIPLY', color, (.3, .29, .27)))
    rough = g.math('ADD', g.math('MULTIPLY', rough, g.math('SUBTRACT', 1., wet)), g.math('MULTIPLY', wet, .14))
    rough = g.math('ADD', g.math('MULTIPLY', rough, g.math('SUBTRACT', 1., moss)), g.math('MULTIPLY', moss, .9))
    g.link(color, color_in); g.link(rough, rough_in)
    return m


# big oblique breaks (three-view WT01): one fracture face made large (the faces around it taken out) and leaning back so it bevels
# the edge: (direction round the outline, height on the side in metres, how far round it reaches, extra depth, lean (+ faces up))
BIG = ((.28, .29, .16, .012, .55), (1.2, .27, .13, .008, .4), (2.35, .3, .15, .012, .6), (3.55, .09, .14, .01, -.45),
       (4.3, .29, .17, .014, .5), (5.05, .27, .13, .008, .35), (5.75, .1, .13, .01, -.4))


def outline(phi):
    """Footprint scale along direction phi (normalised coordinates, x by SL / 2, y by SW / 2): a squarish natural slab outline,
    uneven in a few long swells."""
    c, s_ = abs(math.cos(phi)), abs(math.sin(phi)); n = 2.6
    return (c ** n + s_ ** n) ** (-1 / n) * (1 + .05 * math.sin(2 * phi + .7) + .035 * math.sin(3 * phi + 2.1) + .018 * math.sin(5 * phi + .4))


def stone(P, R):
    """A flat natural stone slab by the creek (three-view WT01, and two photos of flat stone slabs the user gave): an irregular
    outline about 1.5 x 1 m, 0.35 m high; the top flat and worn (dished a little where it is rubbed), ending in a sharp, chipped
    break; the sides rough broken rock, wide flat fracture faces in rough ledges (each one flat facet, as YP04's chisel flakes,
    larger and wider than tall), with a few big oblique breaks (one face made large and leaning). The washing place in the middle of the top carries 'wash'
    (lighter, wet); every fracture face its own tone ('rock_tone')."""
    A, B = SL / 2, SW / 2
    def at(phi, sc, z):
        k = outline(phi) * sc
        return Vector((A * k * math.cos(phi), B * k * math.sin(phi), z))
    def out_dir(phi):
        return Vector((math.cos(phi) / A, math.sin(phi) / B, 0.)).normalized()
    n = 1440; ph = [math.tau * i / n for i in range(n + 1)]       # the foot outline by arc length: a = metres round it
    foot = [at(q, 1., 0.) for q in ph]; S_ = [0.]
    for p0, p1 in zip(foot, foot[1:]): S_.append(S_[-1] + (p1 - p0).length)
    L = S_[-1]
    def phi_of(a):
        a %= L; i = min(bisect.bisect_right(S_, a) - 1, n - 1)
        return ph[i] + (a - S_[i]) / ((S_[i + 1] - S_[i]) or 1.) * (ph[i + 1] - ph[i])
    Rn = (A + B) / 2
    # profile from the underside centre out to the foot, up the side, over the edge, in across the top: (scale, z, how rough)
    # a slab: widest just under the top edge, the sides going in towards the foot (it sits on the bank on a smaller footprint)
    prof = [(.006, 0., 0.), (.5, 0., 0.), (.84, 0., 0.), (.865, .02, .6), (.9, .07, 1.), (.935, .13, 1.), (.965, .2, 1.), (.985, .26, 1.),
            (.997, .3, 1.), (.985, .33, .85), (.955, SH - .003, .45), (.93, SH, .22), (.86, SH, 0.), (.66, SH, 0.), (.42, SH, 0.),
            (.18, SH, 0.), (.006, SH, 0.)]
    arc = [0.]
    for p, q in zip(prof, prof[1:]): arc.append(arc[-1] + math.hypot((q[0] - p[0]) * Rn, q[1] - p[1]))
    ta, tb = arc[3], arc[12]                       # the broken band: from the foot over the top edge onto the top

    def along(t):                                  # profile at distance t: scale, z, roughness weight, outward normal (radial, z)
        k = max(0, min(len(prof) - 2, next((i for i in range(len(arc) - 1) if t <= arc[i + 1]), len(arc) - 2)))
        p, q = prof[k], prof[k + 1]; u = (t - arc[k]) / ((arc[k + 1] - arc[k]) or 1.)
        dr, dz = (q[0] - p[0]) * Rn, q[1] - p[1]; ln = math.hypot(dr, dz) or 1.
        return p[0] + u * (q[0] - p[0]), p[1] + u * dz, p[2] + u * (q[2] - p[2]), dz / ln, -dr / ln
    sd = R.uniform(0, 50)

    def place(a, t, cut):
        phi = phi_of(a); sc, z, w, nr, nz_ = along(t)
        q = at(phi, sc, z)
        if z >= SH - .002:
            q.z = top_z(q.x, q.y) + .0015 * nz(q.x * 6. + sd, q.y * 6.) - (SH - z)
        # cut straight in on the sides, straight down on the top, turning slowly over the top edge (along the profile's own normal the
        # cuts from the side and the top cross each other in the tight edge and fold the mesh over)
        turn = smooth(arc[7], arc[10], t)
        q -= (out_dir(phi) * (1. - turn) + Vector((0., 0., turn))).normalized() * (cut * w)
        q.z = max(q.z, 0.)
        return tuple(q)

    h, aspect = .085, 1.6
    cells = flakes(R, L, ta, tb, h, .018, .42, aspect)
    for phi, zt, reach, deeper, lean in BIG:
        ac = S_[min(range(n + 1), key=lambda i: abs(ph[i] - phi))]
        tc = next(arc[i] + (zt - prof[i][1]) / ((prof[i + 1][1] - prof[i][1]) or 1.) * (arc[i + 1] - arc[i])
                  for i in range(3, len(prof) - 1) if prof[i][1] <= zt <= prof[i + 1][1])
        d2 = lambda c: (((c[0] - ac + L / 2) % L - L / 2) / reach) ** 2 + ((c[1] - tc) / (reach * .55)) ** 2
        big = min(cells, key=d2)
        cells[:] = [c for c in cells if c is big or d2(c) > 1.]
        big[0], big[1] = ac, tc
        big[2] += deeper; big[3] *= .3; big[4] = math.tan(lean) * .5; big[6] = 1.
    V3, faces, bot, top = facet_shell(cells, L, ta, tb, .4 / Rn, 160, .003, h, aspect)
    acc = Acc(); ids = {}; cell_of = []
    def vert(key, a_, t, cut):
        if key not in ids:
            ids[key] = len(acc.V); acc.V.append(place(a_, t, cut)); acc.C.append((a_ / L, t / arc[-1], 0.))
        return ids[key]
    for keys, ci in faces:
        acc.F.append(tuple(vert(k, *V3[k]) for k in keys)); cell_of.append(ci)
    def rings_between(t0, t1, step):
        k = max(1, math.ceil(abs(t1 - t0) / step)); return [t0 + (t1 - t0) * j / k for j in range(k + 1)]
    for edge, ts, part in ((top, rings_between(tb, arc[-1], .06)[1:], -1), (bot, rings_between(ta, 0., .3)[1:], -2)):
        angles = [V3[k][0] for k in edge]; prev = [ids[k] for k in edge]
        for j, t in enumerate(ts):
            cur = [vert(('g', t, k), ang, t, 0.) for k, ang in enumerate(angles)]; m = len(cur)
            for k in range(m):
                acc.F.append((prev[k], prev[(k + 1) % m], cur[(k + 1) % m], cur[k])); cell_of.append(part)
            prev = cur
        acc.F.append(tuple(prev)); cell_of.append(part)
    o = acc.build('Washing_Stone', P['stone'], group='Main', grain='x', recalc=True)
    me = o.data
    wash = []
    for vtx in me.vertices:
        x, y, z = vtx.co
        zone = 1. - smooth(.55, 1.05, math.hypot((x + .05) / .52, (y + .04) / .33))
        wash.append((zone * smooth(SH - .03, SH - .008, z), 0., 0.))
    set_attr_list(o, 'wash', wash)
    me.attributes.new('rock_tone', 'FLOAT', 'FACE').data.foreach_set('value', [cells[ci][5] if ci >= 0 else .5 for ci in cell_of])
    # atlas weight: the broken sides and the top are most of what is seen; the underside on the bank next to none
    me.attributes.new('uvw', 'FLOAT', 'FACE').data.foreach_set('value', [3.5 if ci >= 0 else 3. if ci == -1 else .05 for ci in cell_of])
    sharp = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
    owner = {}
    for f, ci in zip(me.polygons, cell_of):
        for ek in f.edge_keys: owner.setdefault(ek, set()).add(ci)
    sharp.data.foreach_set('value', [len(owner.get(e.key, ())) > 1 for e in me.edges])     # face meets face, the top meets the break: hard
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
    1: '洗衣石台（照三視圖 WT01-cand-1）：溪邊一塊約 1.5 × 1 m、高約 0.35 m 的扁平天然石板，輪廓不規則、上寬下縮，頂面平、中間略凹，頂邊是有缺口的斷口；側面是粗糙的破裂岩面：一塊塊寬扁的破裂面成層，加幾個斜切的大面；中間洗衣的地方磨得較亮、有水跡較濕，下半濕深、帶苔，底邊小石和草；'
       '左端縱放一塊刻了深橫槽的搓衣板，中間一個兩道扁竹箍的木盆裝著三摺灰藍色濕布，右前方一支寬板搗衣棒。',
    2: '洗衣石台（洗完）：同一塊石頭；搓衣板立著靠在水那一面，石上攤著三捲擰乾的布、一支搗衣棒和幾個皂角。',
}


def register(ASSETS):
    common = dict(kind='wt01', palette=palette, tex=1024, ver='v003', ref='WT01/WT01-cand-1', slot='A1_QingxiVillage_WashingStone', minTier='standard', clamp_max=.075,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin='footprint centre, z = 0 on the bank; -Y faces the water',
                  based_on='three-view WT01 (cand-1); materials (cr_mats stone, vh_wood, mk_mats bamboo) from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/wt01.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    ASSETS['WT01_01_WashingStone'] = dict(common, zh='洗衣石台', build=build_for(1), box=((-.9, -.65, 0.), (.9, .65, .8)), limit=(1.8, 1.3, .8), note=NOTES[1])
    ASSETS['WT01_02_WashingStoneDone'] = dict(common, zh='洗衣石台（洗完）', build=build_for(2), box=((-.9, -.75, 0.), (.9, .65, .7)), limit=(1.8, 1.4, .7), note=NOTES[2])
