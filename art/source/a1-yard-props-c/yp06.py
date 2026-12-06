"""YP06 split-bamboo drying mat, flat and rolled (C's 11/28 A1 pack, batch C; the yard), on Josh's village-houses-b kit.

Work pack: 2 x 3 m; flat and rolled; the flat ones carry a layer of grain or chillies. Three-view: art/references/YP06/ (cand-4): a
herringbone weave of split bamboo strips, edged with flattened 44 mm-wide culms lashed at intervals and at each corner.
The flat mat is partly covered by seven oblique ridges of ochre rice; the rolled mat is 2 m long and tied with two ropes.
Origin: footprint centre, z = 0 on the ground; the mat's long side along Y.
"""
import math, random
from mathutils import Vector
from ti_core import S
from cr_parts import helix, rope, set_attr_list, set_float
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
from yc_common import Acc, nz, smooth

MW, ML, MT = 2.0, 3.0, .006       # mat width (X), length (Y), thickness
REED, BLOCK, ROD = .054, .162, .022
RAIL_FLATTEN = .77
V = {}


def palette():
    P = {}
    P['mat'] = mat_weave()
    P['rod'] = cm.culm('Border_Rod', green=(.19, .117, .032), straw=(.60, .391, .143), mud_h=0.)
    P['rail'] = border_culm()
    P['twine'] = mm.hemp('Hemp_Twine', (.47, .305, .107), twist=190.)
    P['rope'] = tm.straw('Straw_Rope', (.43, .30, .135), (.15, .09, .034))
    P['rice'] = grain_mat('Paddy_Rice', (.63, .406, .072), (.193, .102, .018), scale=28.15, aspect=3.18, husked=True)
    P['rice_spill'] = grain_surface('Loose_Rice', (.255, .137, .018), (.60, .38, .059))
    P['bean'] = grain_mat('Soy_Beans', (.64, .50, .23), (.29, .19, .061), scale=62., aspect=1.12)
    P['bean_spill'] = grain_surface('Loose_Beans', (.36, .23, .075), (.66, .48, .19))
    P['chilli'] = tm.plain('Dried_Chilli', (.42, .035, .016), rough=.38, noise=.45, scale=30.)
    P['chilli_stem'] = tm.plain('Chilli_Stem', (.07, .07, .025), rough=.7, noise=.3)
    return P


def border_culm():
    m = cm.culm('Flattened_Border_Culm', green=(.18, .125, .038), straw=(.54, .35, .132), mud_h=0.)
    g = tm.G(m)
    out = g.n['OUT_COLOR'].inputs['Color']
    col = out.links[0].from_socket
    grain, _ = tm._grain_coords(g, (2.5, 108., 108.))
    fibre = g.noise(grain, 1., 3, .59)
    col = g.mix(g.maprange(fibre, .39, .28, 0., .63), col, (.096, .066, .028))
    col = g.mix(g.maprange(fibre, .61, .77, 0., .65), col, (.63, .468, .231))
    dirt = g.math('MULTIPLY', g.attr('wrap_grime', 'Fac'), g.maprange(fibre, .25, .71, .94, .48))
    g.link(g.mix(dirt, col, (.068, .043, .018)), out)
    return m


def mat_weave():
    """Three-over, three-under strips with a reversed twill step every six rows."""
    m, g = tm._new('Mat_Weave', 'Main')
    uv = g.attr('wuv')
    warped = g.vmath('ADD', uv, g.vmath('MULTIPLY', g.vmath('SUBTRACT', g.noise(uv, 8., 2, .5, out='Color'), (.5, .5, .5)), (.010, .010, 0.)))
    sep = g.node('ShaderNodeSeparateXYZ')
    g.link(warped, sep.inputs[0])
    x, y = (g.math('DIVIDE', sep.outputs[i], REED) for i in range(2))
    ix, iy = (g.math('FLOOR', a) for a in (x, y))
    fx, fy = (g.math('FRACT', a) for a in (x, y))
    run = round(BLOCK / REED)
    repeat = 2 * run

    def horizontal(i, j):
        phase = g.math('FLOORED_MODULO', j, 2 * repeat)
        step = g.math('MINIMUM', phase, g.math('SUBTRACT', 2 * repeat - 1, phase))
        return g.math('LESS_THAN', g.math('FLOORED_MODULO', g.math('SUBTRACT', i, step), repeat), run)

    def choose(a, b, t):
        return g.math('ADD', a, g.math('MULTIPLY', g.math('SUBTRACT', b, a), t))

    top = horizontal(ix, iy)
    across = choose(fx, fy, top)
    along = choose(fy, fx, top)
    strip_edge = g.math('MINIMUM', across, g.math('SUBTRACT', 1., across))
    lip = g.maprange(strip_edge, .008, .086)
    end_a = choose(horizontal(ix, g.math('SUBTRACT', iy, 1.)),
                   g.math('SUBTRACT', 1., horizontal(g.math('SUBTRACT', ix, 1.), iy)), top)
    end_b = choose(horizontal(ix, g.math('ADD', iy, 1.)),
                   g.math('SUBTRACT', 1., horizontal(g.math('ADD', ix, 1.), iy)), top)
    dip = g.math('MAXIMUM', g.math('MULTIPLY', end_a, g.maprange(along, .20, .02)),
                 g.math('MULTIPLY', end_b, g.maprange(along, .80, .98)))
    ridge = g.math('MULTIPLY', lip, g.math('SUBTRACT', 1., g.math('MULTIPLY', dip, .77)))

    rand = g.node('ShaderNodeTexWhiteNoise', noise_dimensions='1D')
    g.link(choose(g.math('ADD', ix, 190.), iy, top), rand.inputs['W'])
    tone = g.ramp(rand.outputs['Value'], [(0., (.307, .239, .114)), (.09, (.355, .281, .139)),
                                          (.11, (.375, .255, .111)), (.88, (.46, .32, .139)),
                                          (.90, (.495, .375, .201)), (1., (.55, .429, .227))])
    fibre_x = g.noise(g.vmath('MULTIPLY', warped, (2.7, 158., 0.)), 1., 3, .60)
    fibre_y = g.noise(g.vmath('MULTIPLY', warped, (158., 2.7, 0.)), 1., 3, .60)
    fibre = choose(fibre_y, fibre_x, top)
    bundle_x = g.noise(g.vmath('MULTIPLY', warped, (2.1, 79., 0.)), 1., 2, .57)
    bundle_y = g.noise(g.vmath('MULTIPLY', warped, (79., 2.1, 0.)), 1., 2, .57)
    fibres = choose(fibre, choose(bundle_y, bundle_x, top), .42)
    tint = g.ramp(fibres, [(.32, (.35, .30, .23)), (.49, (.84, .78, .70)), (.68, (1.24, 1.17, 1.04))])
    col = g.mix(g.maprange(lip, 0., .92, .62, 0.), g.mul(.81, tone, tint), (.13, .085, .036))
    col = g.mix(g.math('MULTIPLY', dip, .85), col, (.075, .048, .018))
    stains = g.maprange(g.noise(uv, 5.2, 3, .57), .55, .71, 0., .63)
    col = g.mix(stains, col, (.175, .143, .051))
    relief = g.math('ADD', g.math('MULTIPLY', ridge, .58), g.math('MULTIPLY', fibres, .84))
    tm._finish(g, col, .77, 0., g.bump(relief, .67, .0031), sheen=.11, spec=.28)
    return m


def grain_mat(name, light, dark, scale, aspect, husked=False):
    """Husks with a readable long axis, plus broader bundles and darker raked troughs."""
    m, g = tm._new(name, 'Main')
    p = g.geo('Position')

    def kernels(angle, offset):
        rotate = g.node('ShaderNodeVectorRotate', rotation_type='Z_AXIS')
        g.link(g.vmath('ADD', p, offset), rotate.inputs['Vector'])
        rotate.inputs['Angle'].default_value = angle
        axis = g.vmath('MULTIPLY', rotate.outputs['Vector'], (1., aspect, 0.))
        cells = g.node('ShaderNodeTexVoronoi', feature='F1', voronoi_dimensions='2D')
        g.link(axis, cells.inputs['Vector'])
        cells.inputs['Scale'].default_value = scale
        distance = cells.outputs['Distance']
        height = g.maprange(distance, .51, .22) if husked else g.maprange(distance, .52, .18)
        if husked:
            joints = g.node('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', voronoi_dimensions='2D')
            g.link(axis, joints.inputs['Vector'])
            joints.inputs['Scale'].default_value = scale
            separation = g.maprange(joints.outputs['Distance'], .009, .062)
            height = g.math('MULTIPLY', height, separation)
        hue = g.ramp(cells.outputs['Color'], [(.14, (.70, .59, .40)), (.83, (1., .98, .91))])
        shell = g.math('POWER', height, .73 if husked else .60)
        col = g.mul(.50 if husked else .39, g.mix(shell, dark, light), hue)
        if husked:
            # An elongated shoulder catches light before the edge drops into the joint between husks.
            shoulder = g.math('MULTIPLY', g.maprange(distance, .437, .362), g.maprange(distance, .223, .330))
            col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', shoulder, separation), .56), col, (.59, .392, .072))
        return height, col

    ha, ca = kernels(.63, (0., 0., 0.))
    hb, cb = kernels(-.79, (3.62, 4.81, 0.))
    clusters = g.noise(g.vmath('MULTIPLY', p, (1.4, .72, 0.)), 13., 3, .55)
    blend_interval = (.475, .525) if husked else (.46, .54)
    mix = g.maprange(clusters, *blend_interval)
    col = g.mix(mix, ca, cb)
    height = g.math('ADD', g.math('MULTIPLY', ha, g.math('SUBTRACT', 1., mix)), g.math('MULTIPLY', hb, mix))
    broad = g.maprange(g.noise(g.vmath('MULTIPLY', p, (1.8, .75, 0.)), 7., 3, .52), .27, .72)
    shade_stops = [(0., (.72, .58, .48)), (.38, (.86, .75, .64)), (.85, (1., .96, .87)), (1., (1.12, 1.04, .94))] if husked else [
        (0., (.60, .44, .26)), (.42, (.85, .73, .55)), (.85, (1.07, .99, .82)), (1., (1.17, 1.08, .94))]
    shade = g.ramp(g.attr('grain_ridge', 'Fac'), shade_stops)
    col = g.mul(.83, col, shade)
    broad_stops = [(0., (.835, .768, .64)), (1., (1.143, 1.083, 1.0))] if husked else [(0., (.78, .69, .52)), (1., (1.19, 1.11, 1.0))]
    col = g.mul(.69, col, g.ramp(broad, broad_stops))
    tm._finish(g, col, .7, 0., g.bump(height, .75 if husked else .70, .0047 if husked else .0027), spec=.24)
    return m


def grain_surface(name, low, high):
    m, g = tm._new(name, 'Main')
    sep = g.node('ShaderNodeSeparateXYZ')
    g.link(g.attr('cuv'), sep.inputs[0])
    color = g.ramp(sep.outputs['Y'], [(0., low), (1., high)])
    shell = g.maprange(g.math('ABSOLUTE', g.math('SUBTRACT', sep.outputs['X'], .48)), .48, .06, .57, 1.)
    tm._finish(g, g.mix(shell, low, color), .69, 0., spec=.23)
    return m


def lie(x, y):
    """The mat follows a slightly uneven yard: a few millimetres of rise and fall, the edges curling up a touch."""
    e = min(MW / 2 - abs(x), ML / 2 - abs(y))
    return .001 + .006 * (nz(x * .9, y * .9, 1.) + .5) + .012 * (1 - smooth(0., .12, e))   # the underside dips just under z = 0 (flattened by the clamp)


def flat_mat(P, R):
    a = Acc()
    nx, ny = 24, 36
    a.grid(lambda u, v: (-MW / 2 + MW * u, -ML / 2 + ML * v, lie(-MW / 2 + MW * u, -ML / 2 + ML * v)), nx, ny)
    o = a.build('Mat', P['mat'], solid=MT, group='Main', grain='y')
    set_attr_list(o, 'wuv', [((v.co.x + v.co.y) * .7071, (v.co.y - v.co.x) * .7071, 0.) for v in o.data.vertices])
    border(P, R)


def border(P, R):
    """Low, wavering culms with raised bamboo nodes and irregular hemp wraps."""
    inset = .016
    frays = Acc()
    for long, normal, length, count in ((True, MW, ML, 7), (False, ML, MW, 5)):
        span = length - 2 * inset
        for sign in (-1, 1):
            phase = R.uniform(0., math.tau)

            def centre(t):
                walk = span * (t - .5)
                wave = .024 * math.sin(t * 15.5 + phase) + .0075 * math.sin(t * 31. + .6)
                side = sign * (normal / 2 - inset) + wave * max(0., math.sin(math.pi * t)) ** .75
                x, y = (side, walk) if long else (walk, side)
                return Vector((x, y, ROD * RAIL_FLATTEN + .003 + .27 * lie(x, y) + (.003 if not long else 0.)))

            cane = Acc()
            node_gap = R.uniform(.35, .41)
            first = R.uniform(.14, .24)
            steps = round(span / .096)
            stations = {0., span}
            nodes = [first + k * node_gap for k in range(9) if first + k * node_gap < span - .025]
            for node in nodes:
                stations.update(node + step for step in (-.014, -.005, 0., .005, .014))
            tint = R.uniform(.48, .93)
            ties = [.016, *(.092 + .816 * i / (count - 1) + R.uniform(-.034, .034) for i in range(count)), .984]
            for t in ties:
                stations.update(t * span + step for step in (-.035, 0., .035) if 0. < t * span + step < span)
            for i in range(1, steps):
                d = span * i / steps
                if all(abs(d - station) > .006 for station in stations):
                    stations.add(d)
            distances = sorted(stations)
            near = [min(abs(d - node) for node in nodes) for d in distances]
            radii = [ROD * (1. - .07 * d / span) + .0018 * (1. - smooth(.002, .012, n)) for d, n in zip(distances, near)]
            centres = [centre(d / span) for d in distances]
            sides = 8
            cane.tube(centres, radii, sides=sides)
            for j, (x, y, z) in enumerate(cane.V):
                mid_z = centres[j // sides].z
                cane.V[j] = (x, y, mid_z + (z - mid_z) * RAIL_FLATTEN)
            axis = 'y' if long else 'x'
            rod = cane.build('Border_Culm', P['rail'], group='Main', grain=axis)
            set_attr_list(rod, 'bam', [(n, d, tint) for d, n in zip(distances, near) for _ in range(sides)])
            along_axis = int(long)
            set_float(rod, 'wrap_grime', lambda co: 1. - smooth(.010, .035, min(abs(co[along_axis] + span / 2 - t * span) for t in ties)))

            for i, t in enumerate(ties):
                corner = i in (0, len(ties) - 1)
                tangent = centre(t + .008) - centre(t - .008)
                mid = centre(t)
                cord = .0045 if corner else .0032
                radius = ROD * (1.02 - .07 * t)
                wrap = helix(mid, tangent, radius + cord * .82, .035 if corner else .015 + .007 * (i % 3) / 2,
                             3.15 if corner else 1.89 + .17 * (i % 3), phase=phase + i * 1.37)
                wrap = [(x, y, mid.z + (z - mid.z) * RAIL_FLATTEN) for x, y, z in wrap]
                rope('Corner_Binding' if corner else 'Culm_Lash', wrap, cord, P['twine'], seg=4, step=.016,
                     curve=2, group='Main', detail=1)
                mid_fray = i % 3 != 0
                if corner or mid_fray:
                    forward = i == 0 if corner else i % 4 != 0
                    along = tangent.normalized() * (1. if forward else -1.)
                    inward = Vector((-sign, 0., 0.) if long else (0., -sign, 0.))
                    root = mid + Vector((0, 0, radius * RAIL_FLATTEN + cord))
                    across = inward if corner else -inward
                    tip = root + along * (.029 if corner else .014 + .005 * (i % 3)) + across * .026 - Vector((0, 0, .013))
                    fork = root.lerp(tip, .55)
                    frays.tube([root, fork, tip], [.0034, .0027, .0014], sides=4)
                    for spread in (-1., 0., 1.) if corner else (-1., 1.):
                        end = tip + across * (.011 - .002 * spread) + along * (.011 * spread) - Vector((0, 0, .004 * abs(spread)))
                        frays.tube([fork.lerp(tip, .56), tip + along * .003 * spread, end], [.00125, .0009, .00045], sides=3)
    frays.build('Binding_Frays', P['twine'], group='Main', detail=1)


def grain_layer(P, R, kind, y0, y1):
    """Raked grain on a continuous bed, breaking into loose three-dimensional kernels at the edges."""
    rice = kind == 'rice'
    name = 'Rice' if rice else 'Soy_Beans'
    x0, x1 = -MW / 2 + .036, MW / 2 - .036
    crests = (-.93, -.735, -.53, -.335, -.12, .085, .3, .5, .71, .92)
    crest_heights = (.87, 1.09, .93, 1.12, .89, 1.07, .9, 1.1, .95, .86)
    crest_ends = (1.08, .84, 1.08, .9, 1.08, .83, 1.08, .88, 1.08, 1.08)
    tongues = ((-.71, .078, .080), (-.32, .049, .057), (.23, .068, .080), (.66, .085, .064))

    def edge(x, side):
        offset = .034 * nz(x * 10.3, side * 3.3, 2.) + .023 * math.sin(x * 25. + side)
        if rice and side > 0:
            offset *= .65
            offset += max(reach * math.exp(-((x - at) / width) ** 2) for at, reach, width in tongues)
        return (y1 if side > 0 else y0) + offset

    def crest_x(k, y):
        u = (y - y0) / (y1 - y0)
        sweep = (.5 - u) * .42 + .028 * math.sin(y * 5.7 + .72 * k)
        skip = .036 * math.exp(-((u - (.19 + .17 * (k % 4))) / .12) ** 2)
        return crests[k] + sweep + (skip if k % 2 == 0 else -skip)

    def surface(x, y):
        margin = min(x - x0, x1 - x, y - edge(x, -1), edge(x, 1) - y)
        taper = smooth(-.005, .063, margin)
        if rice:
            u = (y - y0) / (y1 - y0)
            wave = 0.
            for k, (amplitude, end) in enumerate(zip(crest_heights, crest_ends)):
                width = .098 + .01 * math.sin(k * 2.7)
                distance = min(1., abs(x - crest_x(k, y)) / width)
                ridge = (.5 + .5 * math.cos(math.pi * distance)) * amplitude
                wave = max(wave, ridge * (1. - smooth(end - .11, end, u)))
            wave *= .91 + .09 * math.sin(y * 6.7 + x * 4.) ** 2
        else:
            bend = .041 * math.sin(y * 2.74 + .32) + .024 * math.sin(y * 5.5) + .049 * y
            wave = (.5 + .5 * math.sin(math.tau * (x - bend) / .283)) ** 1.45
        lump = nz(x * 13., y * 11., 7.)
        height = .0045 + (.028 * wave if rice else .006 * wave) + .0035 * lump
        floor = lie(x, y) + MT / 2
        return floor + .0016 + taper * height, wave * taper

    def fn(u, v):
        x = x0 + (x1 - x0) * u
        lo, hi = edge(x, -1), edge(x, 1)
        y = lo + (hi - lo) * v
        return (x, y, surface(x, y)[0])

    bed = Acc()
    bed.grid(fn, 65 if rice else 37, round((y1 - y0) / .041))
    obj = bed.build(name, P[kind], group='Main', detail=0)
    set_float(obj, 'grain_ridge', lambda co: surface(co.x, co.y)[1] if rice else .8)

    scatter = Acc()
    edge_kernels = 258 if rice else 108
    for k in range(534 if rice else 265):
        x = R.uniform(x0 + .008, x1 - .008)
        if k < edge_kernels:
            side = (-1 if k % 11 == 0 else 1) if rice else (1 if k % 2 == 0 else -1)
            if rice:
                extent = .074 if side > 0 else .037
                if side > 0 and k % 4 == 0:
                    at, _, width = tongues[(k // 4) % len(tongues)]
                    x = R.uniform(at - width, at + width)
                    extent = .103
                offset = -.018 + extent * (1. - math.sqrt(R.random()))
            else:
                offset = R.uniform(-.028, .076) * R.uniform(.35, 1.)
            y = edge(x, side) + side * offset
        else:
            y = R.uniform(y0 + .017, y1 - .023)
            if rice and k % 5 != 0:
                ridge_index = k % (len(crests) - 1)
                start = crest_x(ridge_index, y)
                target = start if k % 5 < 3 else .5 * (start + crest_x(ridge_index + 1, y))
                x = target + R.uniform(-.055, .055)
                x = min(x1 - .007, max(x0 + .007, x))
        if rice and k >= edge_kernels and k % 3 != 0:
            yaw = math.pi / 2 + R.uniform(-.82, .46)
        else:
            yaw = R.uniform(0., math.tau)
        d = Vector((math.cos(yaw), math.sin(yaw), R.uniform(-.15, .15)))
        length = R.uniform(.012, .021) if rice else R.uniform(.010, .016)
        radius = length / (2 * R.uniform(2.1, 2.85) if rice else 2.28)
        if rice:
            length *= 1.17
        z = surface(x, y)[0] + radius * R.uniform(.22, .66)
        kernel(scatter, Vector((x, y, z)), d, length, radius, R.random())
    scatter.build(name + '_Spill', P[kind + '_spill'], group='Main')


def kernel(acc, c, d, length, radius, tone):
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d).normalized()
    base = len(acc.V)
    acc.V.append(tuple(c - d * length * .5))
    acc.C.append((0., tone, 0.))
    for t, r in ((.30, radius), (.69, radius * .86)):
        for i in range(4):
            angle = i * math.tau / 4
            q = c + d * (length * (t - .5)) + (side * math.cos(angle) + up * .81 * math.sin(angle)) * r
            acc.V.append(tuple(q))
            acc.C.append((t, tone, 0.))
    acc.V.append(tuple(c + d * length * .5 + side * radius * .22))
    acc.C.append((1., tone, 0.))
    for i in range(4):
        j = (i + 1) % 4
        acc.F.extend(((base, base + 1 + i, base + 1 + j), (base + 1 + j, base + 1 + i, base + 5 + i, base + 5 + j),
                      (base + 5 + j, base + 5 + i, base + 9)))


def chillies(P, R, y0, y1, n=420):
    a, st = Acc(), Acc()
    x0, x1 = -MW / 2 + .1, MW / 2 - .1
    for k in range(n):
        x = R.uniform(x0, x1); y = R.uniform(y0, y1); yaw = R.uniform(0, math.tau); d = Vector((math.cos(yaw), math.sin(yaw), 0)); sd = Vector((-d.y, d.x, 0))
        Lc = R.uniform(.07, .11); z = lie(x, y) + MT / 2 + .009 + (.012 if R.random() < .3 else 0.)
        bend = R.uniform(-.015, .015); c = Vector((x, y, z))
        a.tube([c - d * Lc / 2, c + sd * bend, c + d * Lc / 2 - Vector((0, 0, .003))], [.0095, .0085, .002], sides=5, cap=True)
        st.tube([c - d * (Lc / 2 + .004), c - d * (Lc / 2 + .016) + Vector((0, 0, .005))], [.003, .0025], sides=3)
    a.build('Chilli', P['chilli'], group='Main')
    st.build('Chilli_Stem', P['chilli_stem'], group='Main', detail=1)


def roll(P, R, upright=False):
    """The mat rolled from its short side into a 2 m roll (outer radius about 0.12 m), tied with two straw ropes; the spiral shows at
    both ends. Lying: along X; upright: standing on one end."""
    turns, r0, r1 = 6.25, .035, .115
    a = Acc()
    L = MW
    def P_(u, v):        # u along the spiral, v along the roll
        t = u * turns * math.tau; r = r0 + (r1 - r0) * u
        return Vector((-L / 2 + L * v, r * math.cos(t), r * math.sin(t)))
    layers = 176
    a.grid(P_, layers, 12)
    o_r = r1
    V['roll_r'] = o_r
    def place(q):
        q = Vector(q)
        if upright: return (q.y, q.z, q.x + L / 2 - .002)
        return (q.x, q.y, q.z + o_r + .002)
    a.V = [place(q) for q in a.V]
    o = a.build('Mat_Roll', P['mat'], solid=MT, group='Main')
    def sheet_uv(u, v):
        arc = math.tau * turns * u * (r0 + (r1 - r0) * u / 2)
        x = L * (v - .5)
        return ((x + arc) * .7071, (arc - x) * .7071, 0.)

    set_attr_list(o, 'wuv', [sheet_uv(u, v) for u, v, _ in a.C])
    end = Acc()
    for v in (0., 1.):
        end.tube([place(P_(i / layers, v)) for i in range(layers + 1)], [.0045] * (layers + 1), sides=5)
    reed = end.build('Rolled_Split_Bamboo_Edge', P['rod'], group='Main', grain='z' if upright else 'x')
    set_attr_list(reed, 'bam', [(.19, u * ML, .66) for _, u, _ in end.C])
    hem = Acc()
    hem.tube([place(P_(1., i / 30)) for i in range(31)], [.0105] * 31, sides=7)
    reed = hem.build('Rolled_Outer_Culm', P['rod'], group='Main', grain='z' if upright else 'x')
    set_attr_list(reed, 'bam', [(abs((u * L + .12) % .39 - .195), u * L, .76) for _, u, _ in hem.C])
    for k, x in enumerate((-.55, .55)):
        pts = []
        for i in range(13):
            t = i / 12 * math.tau
            pts.append(place((x + .004 * math.sin(t * 2), (o_r + .006) * math.cos(t), (o_r + .006) * math.sin(t))))
        rope(f'Roll_Rope_{k}', pts, .0075, P['rope'], group='Main', detail=0, curve=3)
        tail = [place((x, (o_r + .01) * math.cos(-.4), (o_r + .01) * math.sin(-.4))), place((x + .02, (o_r + .06) * math.cos(-.55), (o_r + .04) * math.sin(-.6))),
                place((x + .05, o_r + .07, -o_r * .7))]
        rope(f'Roll_Knot_{k}', tail, .006, P['rope'], group='Main', detail=1)


VAR = {1: ('MatFlat', '曬穀竹蓆（攤平、空）'), 2: ('MatRice', '曬穀竹蓆（鋪稻穀，照三視圖）'), 3: ('MatChilli', '曬穀竹蓆（曬辣椒）'), 4: ('MatBeans', '曬穀竹蓆（曬黃豆）'),
       5: ('MatRolled', '曬穀竹蓆（捲起橫放）'), 6: ('MatRolledUpright', '曬穀竹蓆（捲起立著）')}


def build_for(var):
    def build(P):
        V.clear(); R = random.Random(f'YP06_{var:02d}')
        if var <= 4:
            flat_mat(P, R)
            if var == 2:
                grain_layer(P, R, 'rice', -ML / 2 + .038, .075)
            elif var == 3:
                chillies(P, R, -ML / 2 + .12, ML / 2 - .12)
            elif var == 4:
                grain_layer(P, R, 'bean', -ML / 2 + .062, ML / 2 - .062)
        else:
            roll(P, R, upright=var == 6)
            r = V['roll_r']; Vv, F = [], []
            if var == 5:
                FP.hull_loft(Vv, F, [[(x, -r, 0.), (x, r, 0.), (x, r, 2 * r), (x, -r, 2 * r)] for x in (-MW / 2, MW / 2)])
            else:
                FP.hull_loft(Vv, F, [[(r * math.cos(a), r * math.sin(a), z) for a in [k * math.tau / 10 for k in range(10)]] for z in (0., MW)])
            S['collision_mesh'] = (Vv, F)
        import bpy
        from mathutils import Matrix
        from ti_pipeline import eval_bounds
        bpy.context.view_layer.update()
        lo, _ = eval_bounds(S['parts'])
        shift = Matrix.Translation((0., 0., -lo.z))
        for o in S['parts']:
            o.matrix_world = shift @ o.matrix_world
        S['prop'] = dict(kind='yp06')
    return build


def checks(aid, check, cfg):
    import ti_pipeline as pl
    lo, hi = pl.eval_bounds([o for g, o in S['lods'][0].items()])
    var = int(aid[5:7]); d = hi - lo
    if var <= 4:
        ok = MW <= d.x <= MW + .1 and ML <= d.y <= ML + .1 and .040 <= d.z <= .085
        check('mat_2_by_3_flat', ok, {'size_m': [round(v, 3) for v in d], 'design_m': [MW, ML], 'note': 'flattened 44 × 34 mm culms and hemp lashings included'})
    else:
        L = d.z if var == 6 else d.x
        check('roll_2m', abs(L - MW) < .1, {'roll_length_m': round(L, 3), 'design_m': MW})
    return {'mat_m': [MW, ML]}


NOTES = {
    1: '曬穀竹蓆（攤平、空的）：2 × 3 m，寬約 54 mm 的竹篾以人字紋交疊，可見順紋纖維；四邊夾約 44 × 34 mm 的扁竹竿，綁繩間距不一，角綁和沿邊綁繩都有散鬚。',
    2: '曬穀竹蓆（照三視圖 YP06-cand-4）：略多於半張鋪赭金色稻穀，七道耙脊沿蓆面斜偏約 35 cm，間距約 26–35 cm、起伏約 20–27 mm；三道在收穀邊前中斷。脊溝、脊頂和收穀邊可見金色長稻殼，露出人字竹編和扁竹包邊的繩鬚。',
    3: '曬穀竹蓆：同 YP06_01，滿滿攤著乾辣椒（約 420 根，部分疊兩層）。',
    4: '曬穀竹蓆：同 YP06_01，攤著一層黃豆。',
    5: '曬穀竹蓆捲起來橫放：捲成長 2 m、粗約 0.24 m 的一捲，兩端可見螺旋竹篾包邊，外口留竹竿，兩道草繩綁住。',
    6: '曬穀竹蓆捲起來立著：同 YP06_05，立在地上（高 2 m）。',
}


def register(ASSETS):
    common = dict(kind='yp06', palette=palette, tex=1024, ver='v001', ref='YP06/YP06-cand-4', slot='A1_QingxiVillage_DryingMat', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin='footprint centre, z = 0 on the ground; the mat\'s long side along Y',
                  based_on='three-view YP06 (cand-4; the fold after cand-3); weave, bamboo and hemp materials from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp06.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh) in VAR.items():
        if var <= 4: box = ((-1.06, -1.56, 0.), (1.06, 1.56, .12)); extra = {'no_collision': True}
        elif var == 5: box = ((-1.05, -.25, 0.), (1.05, .25, .3)); extra = {}
        else: box = ((-.25, -.25, 0.), (.25, .25, 2.1)); extra = {}
        ASSETS[f'YP06_{var:02d}_{name}'] = dict(common, zh=zh, build=build_for(var), box=box, limit=tuple(b - a for a, b in zip(*box)), note=NOTES[var], **extra)
