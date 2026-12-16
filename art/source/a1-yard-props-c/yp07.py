"""YP07 potted plants (C's 11/28 A1 pack, batch C; window sills and wall tops; concept 2), on Josh's village-houses-b kit.

Work pack: clay pots and wooden planters with spring onions, herbs and small flowers, 0.3-0.7 m overall; the sill set spans 0.95 m.
Three-view: art/references/YP07/ (cand-4): an unglazed reddish terracotta pot with a thick rolled rim and spring onions, a dark-brown
glazed pot with a bushy perilla (leaves purple underneath), a long low planter box of weathered planks with small white and pink flowers;
worn rims with chips, olive foot stains and soil showing between stalks.
Origin: footprint centre, z = 0 on the sill / ground.
"""
import math, random
from mathutils import Vector
from ti_core import S
from cr_parts import rbox, set_attr_list, set_float
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
import vh_wood as vw
from yc_common import Acc, revolve, disc, nz, smooth, veg_leaf, stalk, tub, ROW_GRID, ROW_STICK

SILL_LENGTH = .95


def foot_stain(g, position, height, outer, depth):
    """Broken islands of olive wear, fading out above the foot."""
    grain = g.noise(position, 58., 3, .62)
    tide = g.noise(position, 19., 3, .6)
    level = g.math('ADD', height, g.math('MULTIPLY', g.math('SUBTRACT', tide, .52), depth * 2.1))
    mask = g.math('MULTIPLY', outer, g.maprange(level, depth, depth * .42))
    island = g.math('ADD', g.math('MULTIPLY', grain, .56), g.math('MULTIPLY', tide, .44))
    mask = g.math('MULTIPLY', mask, g.maprange(island, .438, .569))
    return mask, g.ramp(grain, [(.37, (.048, .065, .012)), (.68, (.169, .208, .036))])


def pot_clay(name, body, glaze, glazed_body=False):
    m = cm.clay(name, body=body, glaze=glaze)
    g = tm.G(m)
    out = g.n['OUT_COLOR'].inputs['Color']
    col = out.links[0].from_socket
    position = g.geo('Position')
    marker = g.node('ShaderNodeSeparateXYZ')
    g.link(g.attr('pot_wear'), marker.inputs[0])
    height, outer, chip = marker.outputs
    worn, olive = foot_stain(g, position, height, outer, .235 if glazed_body else .27)
    flake = g.noise(position, 85., 3, .58)
    bare = g.ramp(flake, [(.25, (.27, .115, .044)), (.76, (.63, .37, .19))])
    rough = g.n['OUT_ROUGH'].inputs[0]
    roughness = rough.links[0].from_socket
    if glazed_body:
        pooled = g.maprange(g.noise(position, 17., 4, .65), .49, .68)
        glaze_mask = g.attr('gmask', 'Fac')
        cool = g.math('MULTIPLY', pooled, g.math('MULTIPLY', glaze_mask, g.maprange(height, .35, .64)))
        col = g.mix(cool, col, (.107, .102, .125))
        edge_noise = g.math('ADD', height, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(position, 27., 3, .62), .5), .34))
        exposed = g.math('MULTIPLY', outer, g.maprange(edge_noise, .293, .206))
        exposed = g.math('MULTIPLY', exposed, g.maprange(flake, .34, .59, .43, 1.))
        earth = g.ramp(flake, [(.28, (.20, .078, .033)), (.51, (.36, .171, .079)), (.73, (.53, .292, .149))])
        col = g.mix(exposed, col, earth)
        roughness = g.math('MAXIMUM', roughness, g.math('MULTIPLY', exposed, .87))
    else:
        specks = g.maprange(flake, .47, .71, 0., .56)
        col = g.mix(specks, col, bare)
    fracture = g.ramp(flake, [(.27, (.40, .160, .056)), (.61, (.79, .488, .239))])
    col = g.mix(g.math('MULTIPLY', chip, g.maprange(flake, .25, .56, .67, 1.)), col, fracture)
    g.link(g.mix(worn, col, olive), out)
    g.link(g.math('MAXIMUM', roughness, g.math('MULTIPLY', g.math('MAXIMUM', worn, chip), .82)), rough)
    return m


def box_wood():
    m = vw.old_wood('Planter_Plank', (.072, .049, .035), (.258, .190, .132),
                    weather=(.197, .162, .130), grey=.56, ground_h=0., period=.017, checks=2.1, wear=.82)
    g = tm.G(m)
    out = g.n['OUT_COLOR'].inputs['Color']
    col = out.links[0].from_socket
    marker = g.node('ShaderNodeSeparateXYZ')
    g.link(g.attr('board_wear'), marker.inputs[0])
    height, joint, edge = marker.outputs
    position = g.geo('Position')
    grain, _ = tm._grain_coords(g, (2.9, 125., 125.))
    fibre = g.noise(grain, 1., 2, .54)
    bundles, _ = tm._grain_coords(g, (5.3, 66., 66.))
    ribbons = g.noise(bundles, 1., 3, .62)
    col = g.mix(g.maprange(fibre, .45, .65, 0., .83), col, (.048, .031, .020))
    patina = g.math('MULTIPLY', g.maprange(fibre, .47, .27), g.maprange(ribbons, .37, .63, .28, .77))
    col = g.mix(patina, col, (.43, .295, .174))
    scuff = g.math('MULTIPLY', edge, g.maprange(g.math('ADD', fibre, g.math('MULTIPLY', ribbons, .55)), .59, .94, .05, .79))
    col = g.mix(scuff, col, (.54, .403, .258))
    knot = g.attr('board_knot')
    knot_axis = g.node('ShaderNodeSeparateXYZ')
    g.link(knot, knot_axis.inputs[0])
    knot_r = g.vmath('LENGTH', g.vmath('MULTIPLY', knot, (1., 1., 0.)))
    knot_r = g.math('ADD', knot_r, g.math('MULTIPLY', g.math('SUBTRACT', fibre, .5), .51))
    knot_r = g.math('ADD', knot_r, g.math('MULTIPLY', g.math('SINE', g.math('MULTIPLY', knot_axis.outputs['X'], 3.7)), .08))
    ring_wave = g.math('SINE', g.math('MULTIPLY', knot_r, 22.))
    rings = g.math('MAXIMUM', g.maprange(ring_wave, .15, .85), g.maprange(knot_r, .32, .06))
    ring_mask = g.math('MULTIPLY', knot_axis.outputs['Z'], g.maprange(knot_r, 1.38, .78))
    ring_mask = g.math('MULTIPLY', ring_mask, g.maprange(ribbons, .34, .61, .49, 1.))
    ridge = g.maprange(ring_wave, -.08, -.87, 0., .75)
    col = g.mix(g.math('MULTIPLY', ring_mask, ridge), col, (.48, .338, .205))
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', ring_mask, rings), .87), col, (.026, .014, .008))
    ku, kv = knot_axis.outputs['X'], knot_axis.outputs['Y']
    split = g.math('ADD', kv, g.math('MULTIPLY', g.math('SUBTRACT', fibre, .5), .24))
    split = g.math('ADD', split, g.math('MULTIPLY', g.math('SINE', g.math('MULTIPLY', ku, 2.6)), .14))
    check = g.math('MULTIPLY', g.maprange(g.math('ABSOLUTE', split), .16, .04),
                   g.maprange(g.math('ABSOLUTE', ku), 2.4, .35))
    check = g.math('MULTIPLY', check, knot_axis.outputs['Z'])
    col = g.mix(check, col, (.022, .013, .008))
    stain_noise = g.noise(position, 29., 3, .6)
    damp = g.math('MAXIMUM', g.maprange(height, .022, .003, 0., .38), g.math('MULTIPLY', joint, .67))
    damp = g.math('MULTIPLY', damp, g.maprange(stain_noise, .29, .68, .52, 1.))
    col = g.mix(damp, col, (.049, .034, .022))
    worn, olive = foot_stain(g, position, height, joint, .052)
    seam = g.math('MULTIPLY', joint, g.math('MULTIPLY', g.maprange(height, .127, .058),
                                                           g.maprange(stain_noise, .49, .62, 0., .95)))
    g.link(g.mix(g.math('MAXIMUM', worn, seam), col, olive), out)
    for node in g.n:
        if node.type == 'BUMP':
            node.inputs['Distance'].default_value = .0018
    bs = next(node for node in g.n if node.type == 'BSDF_PRINCIPLED')
    normal = bs.inputs['Normal']
    relief = g.math('SUBTRACT', g.math('ADD', fibre, g.math('MULTIPLY', ribbons, .42)), g.math('MULTIPLY', check, .73))
    g.link(g.bump(relief, .49, .00135, normal.links[0].from_socket), normal)
    return m


def perilla_veins(material, color):
    g = tm.G(material)
    uv = g.node('ShaderNodeSeparateXYZ')
    g.link(g.attr('cuv'), uv.inputs[0])
    u, v = uv.outputs['X'], uv.outputs['Y']
    width = g.math('ABSOLUTE', g.math('SUBTRACT', u, .5))
    curve = g.math('MULTIPLY', width, g.math('ADD', .37, g.math('MULTIPLY', width, .94)))
    phase = g.math('MULTIPLY', g.math('SUBTRACT', v, curve), 19.2)
    contour = g.math('ABSOLUTE', g.math('SINE', phase))
    branch = g.maprange(contour, .49, .060)
    taper = g.maprange(v, .96, .60)
    fade = g.math('MULTIPLY', g.maprange(width, .50, .06, .28, 1.), taper)
    midrib = g.math('MULTIPLY', g.maprange(width, .047, .012), taper)
    mask = g.math('MAXIMUM', midrib, g.math('MULTIPLY', g.math('MULTIPLY', branch, fade), .77))
    out = g.n['OUT_COLOR'].inputs['Color']
    g.link(g.mix(g.math('MULTIPLY', mask, .55), out.links[0].from_socket, color), out)
    normal = next(node for node in g.n if node.type == 'BSDF_PRINCIPLED').inputs['Normal']
    g.link(g.bump(mask, .32, .0007, normal.links[0].from_socket), normal)
    return material


def palette():
    P = {}
    P['terra'] = pot_clay('Terracotta', body=(.38, .127, .046), glaze=(.2, .08, .036))
    P['glazed'] = pot_clay('Glazed_Pot', body=(.24, .105, .048), glaze=(.065, .031, .022), glazed_body=True)
    P['box'] = box_wood()
    P['tub'] = vw.old_wood('Planter_Tub', (.075, .045, .025), (.25, .16, .085), weather=(.2, .16, .11), grey=.3, ground_h=.05, checks=.7, wear=.6, period=.03)
    P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.09, .085, .05), straw=(.32, .24, .12))
    P['soil'] = mm.soil('Pot_Soil')
    P['scallion'] = stalk('Scallion_Leaf', (.36, .43, .16), (.087, .207, .025), (.11, .245, .032), rough=.45, var=.16, dry=.4, bloom=.18)
    P['scallion_w'] = stalk('Scallion_Base', (.49, .43, .20), (.78, .73, .43), (.46, .54, .17), rough=.45)
    P['perilla'] = perilla_veins(veg_leaf('Perilla_Leaf', (.052, .088, .017), (.105, .218, .028), (.181, .293, .044),
                                        rim=(.112, .046, .035), crinkle=.93, net=.5),
                                 (.430, .486, .125))
    P['perilla_back'] = perilla_veins(veg_leaf('Perilla_Underside', (.065, .022, .028), (.141, .039, .058), (.22, .074, .084),
                                             crinkle=.75, net=.5, age=0.),
                                      (.24, .104, .105))
    P['perilla_stem'] = stalk('Perilla_Stem', (.095, .036, .025), (.135, .047, .025), (.18, .077, .032), rough=.6)
    P['mint'] = veg_leaf('Mint_Leaf', (.03, .075, .02), (.05, .14, .03), (.08, .19, .04), rib=(.08, .17, .05), rib_w=.05, crinkle=1.2)
    P['stem'] = stalk('Herb_Stem', (.08, .07, .04), (.06, .12, .03), (.08, .16, .04), rough=.6)
    P['petal_w'] = tm.plain('Petal_White', (.72, .7, .62), rough=.6, noise=.25, scale=60.)
    P['petal_p'] = stalk('Petal_Rose', (.48, .060, .079), (.75, .135, .177), (.92, .290, .288), rough=.6)
    P['box_petal_p'] = stalk('Box_Petal_Rose', (.48, .033, .067), (.73, .075, .163), (.91, .213, .351), rough=.6)
    P['box_petal_c'] = stalk('Box_Petal_Coral', (.46, .044, .044), (.80, .146, .128), (.96, .313, .232), rough=.6)
    P['flower_eye'] = tm.plain('Flower_Eye', (.6, .42, .05), rough=.7, noise=.4, scale=80.)
    P['flower_leaf'] = veg_leaf('Flower_Leaf', (.083, .102, .018), (.147, .194, .035), (.247, .283, .067),
                                 rib=(.278, .321, .085), rib_w=.045, crinkle=.55)
    P['box_flower_leaf'] = veg_leaf('Box_Flower_Leaf', (.045, .079, .016), (.094, .145, .025), (.206, .272, .050),
                                     rib=(.223, .277, .060), rib_w=.042, crinkle=.52)
    P['flower_leaf_tip'] = veg_leaf('Flower_Leaf_Sunlit', (.068, .096, .019), (.152, .21, .035), (.366, .389, .076),
                                    rib=(.32, .35, .075), rib_w=.045, crinkle=.48)
    P['grass'] = cm.weed_leaf('Pot_Weed', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    P['plank'] = vw.old_wood('Sill_Plank', (.065, .045, .03), (.2, .15, .1), weather=(.18, .17, .15), grey=.5, ground_h=0., wear=.5)
    return P


# ------------------------------------------------------------------ pots
def turn_pot(P, R, c, H, name, mat, profile, radius, rim, broken=False):
    acc = Acc()
    seed = R.uniform(0., 40.)
    rim_radius = max(r for r, _ in profile)
    half_width = (.011 if mat == 'terra' else .014) / rim_radius if not broken else .85
    segments = 80 if radius > .125 else 56
    step = math.tau / segments
    chip_angle = step * round((-1.24 + R.uniform(-.09, .09)) / step)

    def roughen(r, z, a, v):
        return r + .003 * (r / radius) * nz(math.cos(a) * 3 + seed, math.sin(a) * 3, z * 9)

    revolve(acc, c, profile, segments, roughen)
    marks = []
    for i, (x, y, z) in enumerate(acc.V):
        row = i // segments
        a = math.atan2(y - c[1], x - c[0])
        arc = abs(math.remainder(a - chip_angle, math.tau))
        rim_weight = smooth(.72 if broken else .83, .985, (z - c[2]) / H)
        cut = max(0., 1. - (arc / half_width) ** 1.8) * rim_weight
        cut *= 1. if 1 < row <= rim + 2 else 0.
        inset = cut * (.006 if not broken else .016)
        depth = min(.011, H * .066) if not broken else H * .40
        acc.V[i] = (x - math.cos(a) * inset, y - math.sin(a) * inset, z - cut * depth)
        marks.append(((z - c[2]) / H, float(0 < row <= rim), min(1., cut * 4.1)))
    # Close the small discs on the axis so the clay wall has a continuous interior and exterior.
    acc.F.extend((tuple(reversed(range(segments))), tuple(range(len(acc.V) - segments, len(acc.V)))))
    pot = acc.build(name, P[mat], recalc=True, group='Main', grain='z')
    set_attr_list(pot, 'pot_wear', marks)
    return pot


def terracotta(P, R, c, H, name='Pot', broken=False):
    """Rounded unglazed shoulder, flattened lip with a front chip, and an olive-stained foot."""
    rt = H * .52
    shape = [(.06, 0.), (.69, 0.), (.73, .025), (.77, .11), (.88, .29), (.96, .52), (.98, .70),
             (.965, .81), (1.025, .823), (1.075, .855), (1.088, .963), (1.060, .995), (1.01, 1.),
             (.903, .997), (.867, .963), (.864, .85), (.855, .75), (.72, .29), (.63, .12), (.06, .12)]
    turn_pot(P, R, c, H, name, 'terra', [(r * rt, z * H) for r, z in shape], rt, 12, broken)
    return c[2] + H * .908, rt * .879


def glazed(P, R, c, H, name='Glazed_Pot'):
    """Broad treacle-glazed belly, short rolled mouth and an irregular bare-clay foot."""
    rm = H * .674
    shape = [(.05, 0.), (.68, 0.), (.726, .027), (.745, .105), (.79, .19), (.85, .29), (.914, .405),
             (.969, .54), (1., .67), (.983, .77), (.93, .84), (.887, .875), (.947, .909), (.967, .966),
             (.911, 1.), (.821, .995), (.782, .962), (.782, .889), (.836, .782), (.735, .22), (.05, .16)]
    o = turn_pot(P, R, c, H, name, 'glazed', [(r * rm, z * H) for r, z in shape], rm, 14)
    seed = R.uniform(0., 9.)

    def glaze_mask(co):
        a = math.atan2(co.y - c[1], co.x - c[0])
        line = .24 + .060 * math.sin(3 * a + seed) + .048 * math.sin(11 * a - seed) + .024 * math.sin(19 * a)
        line += .051 * nz(co.x * 75., co.y * 75., co.z * 61.)
        return smooth(line - .017, line + .023, (co.z - c[2]) / H)

    set_float(o, 'gmask', glaze_mask)
    return c[2] + H * .915, rm * .809


def planter_box(P, R, c, L=.6, W=.2, H=.17):
    """Three plank courses with uneven 2–6 mm seams, corner cleats and recessed soil."""
    x, y, z = c
    t, gap, cleat, facing = .016, .004, .03, .009
    course = (H - 2 * gap) / 3

    def board(name, at, size, grain='x', joint=False, chips=1, warp=None, detail=0, knot=None):
        seed = R.randrange(999)
        along = int(grain == 'y')
        cross = 1 - along

        def wear(q):
            if chips:
                # A shallow irregular bevel takes a real bite out of one end of the board.
                end = -1. if seed % 2 else 1.
                face = -1. if at[cross] < 0 else 1.
                top = -1. if seed % 3 == 0 else 1.
                inset = (.010 + .001 * (seed % 3) - (size[along] / 2 - end * q[along])
                         - (size[cross] / 2 - face * q[cross]) - (size[2] / 2 - top * q.z)) / 3
                if inset > 0:
                    q[along] -= end * inset
                    q[cross] -= face * inset
                    q.z -= top * inset
            if warp:
                warp(q)

        o = rbox(name, (x + at[0], y + at[1], z + at[2]), size, P['box'], r=.0022, amp=.00065,
                 chips=chips, seed=seed, div=.038, group='Main', grain=grain, flat='z', warp=wear, detail=detail)
        side = int(grain == 'y')
        cross = side if grain == 'z' else 2
        marks = []
        for v in o.data.vertices:
            co = v.co
            joint_dist = size[side] / 2 - abs(co[side])
            edge_dist = size[cross] / 2 - abs(co[cross])
            end_stain = 1. - smooth(.005, .062, joint_dist)
            seam_stain = (1. - smooth(.001, .013, edge_dist)) * (.28 + .72 * end_stain)
            stain = max(end_stain * .62, seam_stain) if joint else 0.
            if joint and grain == 'z':
                stain = max(stain, 1. - smooth(.015, .064, co.z + at[2]))
            marks.append((co.z + at[2], stain, 1. - smooth(.001, .014, edge_dist)))
        set_attr_list(o, 'board_wear', marks)
        if knot is not None:
            knot_x, knot_z = knot
            set_attr_list(o, 'board_knot', [((v.co.x - knot_x) / .039,
                                             (v.co.z - knot_z - .12 * (v.co.x - knot_x)) / .014, 1.)
                                            for v in o.data.vertices])

    def seam_shifts(along, seam, sign):
        centre = .00235 * math.sin(along * 23. + seam * 3. + sign) + .00065 * math.sin(along * 49. - seam * .8)
        half_gap = .001 * math.sin(along * 33. + seam * 2.4 - sign)
        return centre, half_gap

    for i in range(3):
        zc = course / 2 + i * (course + gap)
        for sign in (-1, 1):
            def warp(q, axis=0):
                u = min(1., max(0., q.z / course + .5))
                low, low_gap = seam_shifts(q[axis], i - 1, sign)
                high, high_gap = seam_shifts(q[axis], i, sign)
                lower = low + low_gap if i > 0 else 0.
                upper = high - high_gap if i < 2 else .0008 * math.sin(q[axis] * 30. + sign)
                q.z += (1. - u) * lower + u * upper

            knot = (-.13 * L, -.002) if i == 0 else (.035 * L, .003) if i == 2 else None
            board('Box_Side', (0., sign * (W / 2 - facing - t / 2), zc), (L - 2 * facing, t, course),
                  joint=True, chips=2, warp=warp, knot=knot if sign < 0 else None)
            board('Box_End', (sign * (L / 2 - facing - t / 2), 0., zc), (t, W - 2 * (t + facing), course),
                  'y', True, warp=lambda v: warp(v, 1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx = sx * (L / 2 - cleat / 2)
            board('Box_Cleat', (cx, sy * (W / 2 - facing / 2), H / 2), (cleat, facing, H), 'z', True)
            board('Box_End_Cleat', (sx * (L / 2 - facing / 2), sy * (W / 2 - cleat / 2), H / 2), (facing, cleat, H), 'z', True)
            for level in (.25, .77):
                board('Box_Peg', (cx, sy * W / 2, H * level), (.006, .0026, .007), 'z', chips=0, detail=1)
    board('Box_Bottom', (0., 0., .009), (L - 2 * facing, W - 2 * facing, .018), chips=0)
    return z + H - .018, (L / 2 - facing - t + .001, W / 2 - facing - t + .001)


def soil_top(P, R, c, r, z, rect=None):
    a = Acc()
    if rect:
        hx, hy = rect
        a.grid(lambda u, v: (c[0] - hx + 2 * hx * u, c[1] - hy + 2 * hy * v, z + .006 * nz((c[0] + u) * 9, (c[1] + v) * 9, 2.) + .008 * math.sin(math.pi * u) * math.sin(math.pi * v)), 12, 4)
    else:
        disc(a, (c[0], c[1], 0.), r, z, bump=.005, seed=R.uniform(0, 9), n=28, rings=3, dome=.008)
    a.build('Soil', P['soil'], group='Main', detail=0)


# ------------------------------------------------------------------ plants
def leaf_lens(acc, spine, side, width, stations, cup=0., ruffle=0., seed=0):
    """A curved blade with shared tips, a centre fold, and room for edge teeth."""
    root = len(acc.V); f0 = len(acc.F)
    acc.V.append(tuple(spine(0.)))
    acc.C.append((.5, 0., 0.))
    side = side.normalized()
    for t in stations:
        p = spine(t)
        tangent = (spine(t + .012) - spine(t - .012)).normalized()
        down = side.cross(tangent).normalized()
        w = width(t)
        for across in (-1, 0, 1):
            edge = across * across
            wave = ruffle * math.sin(t * 23. + seed + across * 3.)
            acc.V.append(tuple(p + side * (across * w) + down * (edge * (cup * w + wave))))
            acc.C.append(((across + 1) * .5, t, 0.))
    tip = len(acc.V)
    acc.V.append(tuple(spine(1.)))
    acc.C.append((.5, 1., 0.))
    for side_index in range(2):
        first = root + 1 + side_index
        acc.F.append((root, first, first + 1))
        for row in range(len(stations) - 1):
            i = first + 3 * row
            acc.F.append((i, i + 3, i + 4, i + 1))
        last = tip - 3 + side_index
        acc.F.append((last, tip, last + 1))
    acc.tag(ROW_GRID, f0)


def scallions(P, R, pts, s=1.):
    a, w = Acc(), Acc()
    outer_blades = {1: .30, 4: 2.72, len(pts) - 1: -1.47}
    outer_rng = random.Random('scallion fan')
    for index, c in enumerate(pts):
        c = Vector(c)
        w.tube([c - Vector((0, 0, .009)), c + Vector((0, 0, .0144 * s + .0108)), c + Vector((0, 0, .0444 * s + .012))],
               [.0114 * s, .01068 * s, .0084 * s], sides=6)
        # Shoots branch from a shared root inside each pale stalk and end in single pointed tips.
        root = len(a.V)
        a.V.append(tuple(c + Vector((0, 0, .004 * s))))
        a.C.append((.5, 0., 0.))
        turns = 5 if index % 3 == 0 else 4
        fan = R.uniform(0., math.tau)
        for k in range(turns + int(index in outer_blades)):
            outward = k == turns
            rng = outer_rng if outward else R
            ang = fan + k * math.tau / turns + rng.uniform(-.51, .51)
            lean = rng.uniform(.035, .34)
            reach = rng.random()
            L = (.14 + .112 * reach) * (1. + .30 * reach ** 1.45) * s - .008
            if outward:
                ang = outer_blades[index]
                lean, L = .26, (.15 + .045 * reach) * s
                if index == 4:
                    L *= .88
            d = Vector((math.cos(ang), math.sin(ang), 0))
            side = Vector((-d.y, d.x, 0.))
            sway = rng.uniform(-.10, .10) * L
            b0 = c + d * rng.uniform(0, .004 * s) + Vector((0, 0, .017 * s + .010))
            bend = rng.uniform(.16, .53) if k % 3 == 0 else rng.uniform(-.11, .13)
            if outward:
                bend = .72 + .21 * reach
            else:
                L *= 1. - .29 * max(0., bend) / .53
            pp = [b0 + d * (L * t * math.sin(lean + bend * t * t)) + side * (sway * t * t)
                  + Vector((0, 0, L * t * math.cos(lean + bend * t * t))) for t in (0., .17, .37, .60, .83, 1.)]
            thickness = 1.30 * (.82 + .18 * s) * (1.12 + .13 * reach)
            sides = 5
            first = a.tube(pp[:-1], [r * thickness for r in (.00355, .00365, .00325, .00245, .00145)],
                           sides=sides, cap=False, v0=.04, v1=.83)
            tip = len(a.V)
            a.V.append(tuple(pp[-1]))
            a.C.append((.5, 1., 0.))
            last = tip - sides; f0 = len(a.F)
            for j in range(sides):
                following = (j + 1) % sides
                a.F.append((root, first + following, first + j))
                a.F.append((last + j, last + following, tip))
            a.tag(ROW_STICK, f0)                   # the fans closing the blade at root and tip
    a.build('Scallion_Leaf', P['scallion'], group='Main', rows=True)
    w.build('Scallion_Base', P['scallion_w'], group='Main', rows=True)


def perilla(P, R, c, r, h, n):
    """Tiered broad leaves with a toothed outline and burgundy undersides."""
    lv, st = Acc(), Acc()
    c = Vector(c); lv.at(c)
    for k in range(n + 2):
        peak = k in (0, 3)
        under_peak = k >= n
        a = (.19 if k == 0 else 2.93 if k == 3 else k * 2.39996) + R.uniform(-.12, .12)
        d = Vector((math.cos(a), math.sin(a), 0))
        reach = r * 1.17 * (R.uniform(.67, .79) if peak else R.uniform(.86, 1.03))
        rise = h * (1.08 if k == 0 else .99 if k == 3 else R.uniform(.47, .73))
        if peak:
            rise += min(.015, .09 * h)
        elif under_peak:
            a = -.83 if k == n else -2.26
            d = Vector((math.cos(a), math.sin(a), 0.))
            reach *= .51
            rise = h * (.80 if k == n else .85)
        pts = [c + d * reach * (.12 + .88 * t ** 1.4) + Vector((0, 0, rise * t)) for t in (0., .31, .59, .81, 1.)]
        st.tube(pts, [.0034, .003, .00245, .0019, .00125], sides=4)
        for j, p in enumerate(pts[1:], 1):
            if under_peak and j == 1:
                continue
            for side in (-1, 1):
                ang = a + side * R.uniform(.55, 1.28) + (.72 if j % 2 else -.17)
                crest = peak and j == 4
                face = k in (2, 4, 5) and j in (2, 3)
                front = crest or face or under_peak or (j >= 2 and (k + 2 * j + side) % 5 < 2)
                if crest:
                    ang = a + side * (.76 if side < 0 else .88)
                elif peak and j == 3:
                    ang = a + (.82 if side > 0 else math.pi - .38)
                elif under_peak:
                    ang = a + side * (.77 + .21 * j)
                elif front:
                    ang = (-2.76 if side < 0 else -.39) + R.uniform(-.30, .30)
                d_leaf = Vector((math.cos(ang), math.sin(ang), 0))
                roll = R.uniform(-.47, .47)
                if (k + j + side) % 6 == 0 and not (crest or under_peak):
                    roll += math.copysign(.85, roll)
                across = Vector((-d_leaf.y, d_leaf.x, roll))
                length = min(.098, r * .78 * (1.01 - .085 * j) * R.uniform(.88, 1.12))
                if crest:
                    length *= .76
                elif under_peak:
                    length *= .58 + j * .045
                elif front:
                    length *= .83
                lift = R.uniform(.20, .58) if j > 2 else R.uniform(.17, .39)
                fall = R.uniform(.17, .49) if peak else R.uniform(.42, .77)
                if crest:
                    lift = .86 if side < 0 else .57
                    fall *= .55
                elif face:
                    lift = .28 + .18 * lift
                    fall = .44 + .21 * fall
                elif under_peak:
                    lift, fall = .61 + .11 * side, .45
                elif peak and j == 3:
                    lift = .63
                    fall = .34
                elif (k + side) % 3 == 0 and j > 2:
                    lift += .76
                    fall *= .53
                if front:
                    tangent = Vector((d_leaf.x, d_leaf.y, lift - fall)).normalized()
                    across = Vector((.12 * side, -.86, R.uniform(.72, 1.05))).cross(tangent)
                    underside = (crest and k == 3 and side > 0) or (k in (4, 6) and j == 3 and side < 0)
                    if underside:
                        across.negate()
                base = p + d_leaf * length * .16 + Vector((0, 0, .006))
                st.tube([p, base], [.0014, .0010], sides=3)

                def blade(t):
                    return base + d_leaf * (length * t) + Vector((0, 0, length * (lift * t - fall * t * t)))

                def width(t):
                    outline = math.sin(math.pi * t ** .73) ** .87
                    teeth = 1. - .155 * (.5 + .5 * math.cos(math.tau * 5 * t))
                    return length * .50 * outline * teeth

                if crest or (j == 3 and face):
                    stations = tuple(i * .1 for i in range(1, 10))
                elif j == 1 or under_peak:
                    stations = (.16, .34, .60, .79)
                else:
                    stations = (.12, .21, .36, .48, .60, .73, .89)
                leaf_lens(lv, blade, across, width, stations, cup=.12, ruffle=.00145, seed=k + j)
    # inner shoots fill the crown between the main stems: smaller leaves, layered, some of them all burgundy
    dark = Acc(); dark.at(c)
    for k in range(int(n * 2.2)):
        a = R.uniform(0, math.tau); d = Vector((math.cos(a), math.sin(a), 0))
        reach = r * R.uniform(.25, .7); rise = h * R.uniform(.35, .92)
        pts = [c + d * reach * t + Vector((0, 0, rise * (t ** .8))) for t in (0., .5, 1.)]
        st.tube(pts, [.0026, .002, .0013], sides=3)
        for j, p in enumerate(pts[1:]):
            for side in (-1, 1):
                ang = a + side * R.uniform(.5, 1.4); d_leaf = Vector((math.cos(ang), math.sin(ang), 0))
                length = min(.085, r * R.uniform(.5, .75) * (1. - .12 * j))
                lift, fall = R.uniform(.15, .55), R.uniform(.35, .7)
                base = p + Vector((0, 0, .004))
                leaf_lens(dark if R.random() < .16 else lv,
                          lambda t, base=base, d_leaf=d_leaf, length=length, lift=lift, fall=fall: base + d_leaf * (length * t) + Vector((0, 0, length * (lift * t - fall * t * t))),
                          Vector((-d_leaf.y, d_leaf.x, R.uniform(-.4, .4))),
                          lambda t, length=length: length * .5 * math.sin(math.pi * t ** .73) ** .87 * (1. - .155 * (.5 + .5 * math.cos(math.tau * 5 * t))),
                          (.12, .25, .42, .6, .78), cup=.12, ruffle=.0012, seed=k * 3 + j)
    if dark.F:
        dark.build('Perilla_Dark', P['perilla_back'], solid=.00125, group='Main', back_w=.25, rim_w=.04, rows=True, seen_w=3.)
    lv.build('Perilla', P['perilla'], solid=.00125, group='Main', back_mat=P['perilla_back'], back_w=.25, rim_w=.04, rows=True, seen_w=3.)
    st.build('Perilla_Stem', P['perilla_stem'], group='Main', detail=1, rows=True)


def herb(P, R, c, kind, r=.12, h=.26, n=None):
    """Herb crowns with opposite leaf pairs, broad for perilla and compact for mint."""
    if kind == 'perilla':
        perilla(P, R, c, r, h, n or 9)
        return
    lv, st = Acc(), Acc(); c = Vector(c); lv.at(c)
    n = n or 13
    for k in range(n):
        a = k / n * math.tau + R.uniform(-.3, .3); rr = r * R.uniform(.15, .55); lean = R.uniform(.15, .55)
        d = Vector((math.cos(a), math.sin(a), 0)); hh = h * R.uniform(.7, 1.)
        base = c + d * rr * .3
        pts = [base + d * (rr * t + hh * t * math.sin(lean) * .5) + Vector((0, 0, hh * t)) for t in [i / 4 for i in range(5)]]
        st.tube(pts, [.004, .0036, .003, .0024, .0016], sides=4)
        for j in range(1, 5):
            p = pts[j]; Ll = .04 * (1.15 - .15 * j) * R.uniform(.85, 1.1)
            for side in (-1, 1):
                ang = a + side * math.pi / 2 + j * .9 + R.uniform(-.2, .2); dd = Vector((math.cos(ang), math.sin(ang), 0))
                droop = R.uniform(-.1, .25)
                lv.leaf(lambda v, p=p, dd=dd, Ll=Ll, droop=droop: p + dd * (Ll * v) + Vector((0, 0, Ll * (.25 * v - droop * v * v))), Vector((-dd.y, dd.x, 0)),
                        lambda v, Ll=Ll: Ll * .4 * math.sin(math.pi * min(.05 + v, 1.) ** .8), nu=2, nv=4, cup=.3, ruffle=.001, seed=j)
        # a crown cluster at the top
        top = pts[-1]
        for side in range(3):
            ang = R.uniform(0, math.tau); dd = Vector((math.cos(ang), math.sin(ang), .6)).normalized(); Ll = .025
            lv.leaf(lambda v, p=top, dd=dd, Ll=Ll: p + dd * (Ll * v), Vector((-dd.y, dd.x, 0)), lambda v, Ll=Ll: Ll * .35 * math.sin(math.pi * min(.05 + v, 1.)), nu=2, nv=3, cup=.4)
    lv.build('Mint', P['mint'], solid=.0015, group='Main', back_w=.15, rim_w=.04, rows=True, seen_w=3.)
    st.build('Herb_Stem', P['stem'], group='Main', detail=1, rows=True)


def flowers(P, R, points, h=.13, front_rim=None, tall_end=False, low_shoots=()):
    """Leafy sprays over a carpet of short shoots, with five-petalled flowers at several heights."""
    lv, warm, st, pw, pp, coral, ey = (Acc() for _ in range(7))
    trough = front_rim is not None
    trailing_drops = {0: .116, 7: .101, 8: .078, 14: .090, 21: .071} if tall_end else {}

    def leaf(p, a, length, lift, outer=True):
        d = Vector((math.cos(a), math.sin(a), 0))
        variation = math.sin(a * 1.73 + length * 71.)
        roll = (.69 if tall_end else .68) * variation if trough else 0.
        width = .325 if tall_end else .40 if trough else .36
        curl = .27 if tall_end else .48 if trough else .31
        stations = (.31, .65)
        if trough and outer and (tall_end or variation > .20):
            stations = (.19, .38, .62, .82) if tall_end else (.23, .48, .74)
        acc = warm if trough and variation > (.28 if outer else .78) else lv

        def outline(t):
            edge = 1. + .15 * math.sin(t * 23. + a * 2.) if tall_end else 1.
            return length * width * math.sin(math.pi * t ** (.79 + .13 * variation)) * edge

        leaf_lens(acc, lambda t: p + d * (length * t) + Vector((0, 0, length * (lift * t - curl * t * t))),
                  Vector((-d.y, d.x, roll)), outline, stations, cup=.09 if tall_end else .19 if trough else .34,
                  ruffle=.0006 if tall_end else 0., seed=a)

    def flower(pet, q, radius, phase, small=False, bud=False):
        tilt = R.uniform(-2.25, -.75) if trough else R.uniform(-.70, .34)
        normal = Vector((R.uniform(-.58, .58), tilt, 1.)).normalized()
        u = normal.cross(Vector((0, 1, 0))).normalized()
        v = normal.cross(u)
        count = 3 if bud else 5
        for i in range(count):
            a = i * math.tau / count + phase
            d = u * math.cos(a) + v * math.sin(a)
            r = radius * (1. + .12 * math.sin(i * 3.7 + phase))
            spread, rise = (.42, 1.19) if bud else (1., .34)
            leaf_lens(pet, lambda t: q + d * (r * t * spread) + normal * (r * (rise * t - .09 * t * t)), normal.cross(d),
                      lambda t: r * .43 * math.sin(math.pi * t ** 1.30) ** .65,
                      (.57,) if small or bud else (.49, .82), cup=-.22)
        if not bud:
            ey.tube([q - normal * .001, q + normal * .0037], [radius * .25, radius * .20],
                    sides=5 if trough else 6)

    def spray(root, phase, pet, number):
        direction = Vector((math.cos(phase), math.sin(phase) - .48, .65))
        for i in range(number):
            branch = phase + i * 2.39996
            base = root + direction * (.009 * i)
            q = base + Vector((math.cos(branch) * .017, math.sin(branch) * .014 - .007, .015 + .004 * (i % 3)))
            st.tube([base, q], [.0012, .00078], sides=3)
            bud = i % 3 == 1
            flower(pet, q, R.uniform(.008, .011) if bud else R.uniform(.014, .019), branch,
                   small=i % 3 != 0, bud=bud)
            if i % 3 == 1:
                leaf(base, branch + .72, .025 + .004 * (i % 2), .44, outer=False)
        st.tube([root, root + direction * (.009 * (number - 1))], [.0015, .001], sides=3)

    mound_scale = .90 if tall_end else .96 if trough else 1.
    for k, p in enumerate(points):
        c = Vector(p)
        progress = k / max(1, len(points) - 1) if trough else .5
        trailing = k in trailing_drops
        if tall_end:
            group, shoot = divmod(k, 7)
            pet = pw if k in (8, 18) else coral if k % 4 in (0, 3) else pp
            tall = shoot in (2, 4, 6)
            crest = (.37, .56, .73, 1.)[group]
            if tall:
                hh = h * crest * (1. if shoot == 4 else R.uniform(.78, .89))
            else:
                hh = h * crest * R.uniform(.31, .61)
        elif trough:
            pet = pp if progress + R.uniform(-.065, .065) > .51 else pw
            tall = k % 3 == 2 or k % 6 == 3
            cluster = max(.78 * math.exp(-((progress - .25) / .17) ** 2),
                          math.exp(-((progress - .86) / .17) ** 2))
            hh = h * (R.uniform(.60, .69) + .31 * cluster if tall else R.uniform(.30, .62))
            if tall and pet is pw:
                hh *= .85
        else:
            pet = pp if R.random() < .52 else pw
            tall = k % 6 in (1, 4)
            hh = h * (R.uniform(.76, 1.) * .83 if tall else R.uniform(.28, .62))
        phase = R.uniform(0., math.tau)
        lean = Vector((math.cos(phase), math.sin(phase), 0)) * R.uniform(.018, .054)
        if tall_end and tall:
            lean.x = .019 + .062 * progress + .018 * math.cos(phase)
            lean.y = -.015 + .043 * math.sin(phase)
            if group == 2:
                lean.x += .018
            elif group == 3 and shoot == 2:
                lean.x -= .074
        mid = c + Vector((0, 0, hh * .49)) + lean * .34
        high = c + Vector((0, 0, hh * .75)) + lean * .68
        top = c + Vector((0, 0, hh)) + lean
        if tall_end and tall:
            mid.x += .019 * math.sin(phase * 1.7)
            mid.y += .014 * math.cos(phase * 1.7)
            high.x += .010 * math.cos(phase * 1.9)
        if trailing:
            spill = -.061 + .029 * group
            mid = Vector((c.x + spill * .45, front_rim + .004, c.z + .050 + .009 * (k % 3)))
            high = Vector((c.x + spill * .74, front_rim - .024 - .007 * (k % 3), c.z + .006))
            top = Vector((c.x + spill, front_rim - .058 - .017 * (k % 3), c.z + .018 - trailing_drops[k]))
        elif trough and k % (4 if tall_end else 3) == 0:
            mid.y -= .012
            high.y -= .024
            top.y -= .032
        st.tube([c, mid, high, top], [.0027, .0022, .00165, .00125], sides=4)
        for j in range(3 if trough else 5):
            base = c.lerp(mid, R.uniform(.23, .63))
            leaf(base, phase + j * 2.39996, R.uniform(.037, .061) * mound_scale,
                 R.uniform(-.2 if tall_end else .2, .68), outer=False)
        tier = (mid, high) if tall or tall_end else (mid,)
        for j, node in enumerate(tier):
            for side in (-1, 1):
                leaf(node, phase + j * 1.6 + side * 1.17, R.uniform(.032, .063) * (1. - .14 * j),
                     R.uniform(-.28 if tall_end else .37, 1.03 if tall_end else .78))
        if tall_end and (tall or trailing or shoot in (3, 5)):
            shoulder_node = mid.lerp(high, .53)
            leaf(shoulder_node, phase + 2.68, .050 if trailing else .065, .43)
            leaf(shoulder_node, phase - 1.01, .057, .49)
            leaf(high.lerp(top, .47), phase + .35, .046, .68)
            bridge = k in (3, 12, 17, 26)
            if tall or bridge:
                # Side branches cross the clump boundaries below the highest flowers.
                side = -1 if shoot in (2, 4) or k == 26 else 1
                reach = side * (.066 + .022 * math.sin(phase))
                if group == 0 and side < 0:
                    reach = max(reach, -.344 - shoulder_node.x)
                if group == 3:
                    reach *= 1.30 if side < 0 else .40
                joint = shoulder_node + Vector((reach * .47, -.025 * math.cos(phase), .026))
                twig = joint + Vector((reach * .53, -.027, .023 + .019 * math.sin(phase)))
                st.tube([shoulder_node, joint, twig], [.0016, .00125, .00085], sides=3)
                leaf(joint, phase - .6, .046, .28, outer=False)
                leaf(twig, -.39 if side > 0 else -2.46, .041, .53)
                if k in (3, 6, 12, 17, 20, 23, 25, 26):
                    azimuth = -2.49 if k in (23, 25) else phase * .54
                    spray(twig, azimuth, pw if k in (3, 17) else coral if k % 4 == 0 else pp, 4 + k % 3)
        elif trough and tall:
            shoulder_node = mid.lerp(high, .47)
            leaf(shoulder_node, -1.10 + .43 * math.sin(phase), .040, .57)
            leaf(shoulder_node, phase + 1.91, .045, .52)
        if trough and not tall_end:
            leaf(mid.lerp(high, .34), phase - 1.65, R.uniform(.037, .054), R.uniform(.22, .64))

        if tall_end:
            blossoms = 3 + int(shoot == 4) if tall else 2 if trailing or shoot == 3 else 0
        elif trough:
            blossoms = 2 + int(tall and k % 4 == 2) - int(k % 8 == 1)
        else:
            blossoms = 1 + int(R.random() < (.74 if tall else .25))
        for f in range(blossoms):
            q = top
            if f:
                node = high.lerp(top, .30 + .14 * f) if tall_end else high
                if trough and not tall_end and k % 3 == 0 and f == 1:
                    node = mid.lerp(high, .66)
                branch = phase + f * 2.48
                reach = R.uniform(.018, .032) if tall_end else R.uniform(.020, .041)
                lift = R.uniform(-.025, .003) if trailing else R.uniform(.012, .035) if tall_end else R.uniform(.019, .048)
                q = node + Vector((reach * math.cos(branch), reach * math.sin(branch) - .008, lift))
                st.tube([node, node.lerp(q, .56) + Vector((0, 0, .004)), q], [.00155, .00125, .00105], sides=3)
            r = R.uniform(.013, .021) * (1. if f == 0 else .84)
            if trough:
                r *= 1.14 if f == 0 else 1.03
            flower(pet, q, r, phase + f * .86, small=trough and f > 0,
                   bud=tall_end and tall and f == 2)

    for k, point in enumerate(low_shoots):
        c = Vector(point)
        drape = k % 2 == 0
        mid = c + Vector((.012 * math.sin(k), -.013, .038 + .005 * (k % 3)))
        tip = mid + Vector((.014 * math.cos(k), -.020, .029 + .007 * (k % 3)))
        if drape:
            mid.y = front_rim + .006
            tip.y, tip.z = front_rim - .019, c.z + .010 - .007 * (k % 3)
        st.tube([c, mid, tip], [.0022, .0016, .001], sides=4)
        for j, p in enumerate((c.lerp(mid, .52), mid, mid.lerp(tip, .62), tip)):
            angle = -math.pi / 2 + (-1) ** j * (.42 + .24 * math.sin(k + j)) if drape else k * .98 + j * 2.4
            leaf(p, angle, .030 + .005 * ((k + j) % 3), .16 if drape else .54)
    if trough and points:
        # A leafy cushion between the shoots: small leaves packed into a low dome, flowers sitting on its crown (the reference
        # boxes read as one mound of foliage, not as separate stems).
        xs = [p[0] for p in points]; ys = [p[1] for p in points]; z0 = points[0][2]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        cx, cy, ax, ay = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + .02, (y1 - y0) / 2 + .02
        hc = h * (.52 if tall_end else .62)

        def dome(x, y):
            q = ((x - cx) / ax) ** 2 + ((y - cy) / ay) ** 2
            bump = .82 + .18 * math.sin(x * 37. + 1.3) * math.cos(y * 29.)
            return hc * max(0., 1 - q) ** .45 * bump

        area = 4 * ax * ay
        for i in range(int(area * (5600 if tall_end else 4800))):
            x = R.uniform(x0 - .01, x1 + .01); y = R.uniform(y0 - .01, y1 + .01)
            top = dome(x, y)
            if top <= .01: continue
            depth = R.uniform(.45, 1.) ** .6
            p = Vector((x, y, z0 + top * depth))
            out = Vector(((x - cx) / ax, (y - cy) / ay * 1.6, 0.))
            a = math.atan2(out.y, out.x) + R.uniform(-1.4, 1.4) if out.length > .25 else R.uniform(0, math.tau)
            d = Vector((math.cos(a), math.sin(a), 0.))
            L = R.uniform(.028, .046) * (1.12 if depth > .85 else 1.) * (1.18 if tall_end else 1.)
            lift, curl = R.uniform(.15, .65), R.uniform(.25, .5)
            acc = warm if depth > .8 and R.random() < .6 else lv
            leaf_lens(acc, lambda t, p=p, d=d, L=L, lift=lift, curl=curl: p + d * (L * t) + Vector((0, 0, L * (lift * t - curl * t * t))),
                      Vector((-d.y, d.x, R.uniform(-.3, .3))), lambda t, L=L: L * .4 * math.sin(math.pi * t ** .8),
                      (.3, .66), cup=.22, seed=i)
            if R.random() < .3:
                st.tube([Vector((x, y, z0)), p], [.0016, .0012], sides=3)
        if tall_end:
            # An upper cloud of leaves between the tall sprays, rising toward the right end, so the clump reads as one
            # bush (the concept planter is a full mound of foliage taller than the box, not separate stems).
            for i in range(int(area * 2100)):
                x = R.uniform(x0, x1 + .01); y = R.uniform(y0, y1)
                base = dome(x, y)
                if base <= .01: continue
                prog = (x - x0) / max(1e-6, x1 - x0)
                yy = (y - cy) / ay
                ceil = h * (.5 + .38 * prog) * max(0., 1 - yy * yy) ** .5 * (.86 + .14 * math.sin(x * 23. + y * 17.))
                if ceil <= base + .02: continue
                f = R.uniform(.05, 1.) ** 1.25
                p = Vector((x + R.uniform(-.01, .01), y, z0 + base + (ceil - base) * f))
                a = R.uniform(0, math.tau) if abs(yy) < .4 or R.random() < .45 else (-math.pi / 2 if yy < 0 else math.pi / 2) + R.uniform(-2., 2.)
                d = Vector((math.cos(a), math.sin(a), 0.))
                L = R.uniform(.026, .06)
                lift, curl = R.uniform(-.2, .9), R.uniform(.15, .6)
                acc = warm if f > .5 and R.random() < .6 else lv
                leaf_lens(acc, lambda t, p=p, d=d, L=L, lift=lift, curl=curl: p + d * (L * t) + Vector((0, 0, L * (lift * t - curl * t * t))),
                          Vector((-d.y, d.x, R.uniform(-.9, .9))), lambda t, L=L: L * .38 * math.sin(math.pi * t ** .8),
                          (.3, .66), cup=.2, seed=i + 9000)
                if R.random() < .45:
                    st.tube([Vector((x, y, z0 + base * .7)), p], [.0015, .0011], sides=3)
                if (f > .55 or yy < -.55) and R.random() < .42:
                    pet = pw if R.random() < .15 else coral if R.random() < .4 else pp
                    rr = R.uniform(.013, .019); ph = R.uniform(0, math.tau)
                    q = p + Vector((0, 0, .008))
                    nrm = Vector((R.uniform(-.4, .4), R.uniform(-1., -.3), 1.)).normalized()
                    u = nrm.cross(Vector((0, 0, 1))).normalized(); v = nrm.cross(u)
                    for i5 in range(5):
                        ang = ph + i5 * math.tau / 5; dd = u * math.cos(ang) + v * math.sin(ang)
                        leaf_lens(pet, lambda t, q=q, dd=dd, rr=rr, nrm=nrm: q + dd * (rr * t) + nrm * (rr * .14 * t * t), nrm.cross(dd),
                                  lambda t, rr=rr: rr * .52 * math.sin(math.pi * min(.999, t ** .62)) ** .7, (.35, .7), cup=-.06)
                    ey.tube([q - nrm * .001, q + nrm * .003], [rr * .26, rr * .2], sides=6)
                    st.tube([p, q], [.0011, .0009], sides=3)
        for i in range(int(area * (650 if tall_end else 800))):
            x = R.uniform(x0, x1); y = R.uniform(y0, y1 - (y1 - y0) * .2)
            top = dome(x, y)
            if top <= .03: continue
            q = Vector((x, y, z0 + top * R.uniform(1., 1.1) + .014))
            prog = (x - x0) / max(1e-6, x1 - x0)
            if tall_end:
                pet = pw if R.random() < .18 else coral if R.random() < .4 else pp
            else:
                pet = pp if prog + R.uniform(-.12, .12) > .5 else pw
            # an open, flat five-petalled face turned toward the front and up
            rr = R.uniform(.014, .02); ph = R.uniform(0, math.tau)
            nrm = Vector((R.uniform(-.35, .35), R.uniform(-1.1, -.45), 1.)).normalized()
            u = nrm.cross(Vector((0, 0, 1)) if abs(nrm.z) < .99 else Vector((1, 0, 0))).normalized(); v = nrm.cross(u)
            for i5 in range(5):
                ang = ph + i5 * math.tau / 5; dd = u * math.cos(ang) + v * math.sin(ang)
                leaf_lens(pet, lambda t, q=q, dd=dd, rr=rr, nrm=nrm: q + dd * (rr * t) + nrm * (rr * .14 * t * t), nrm.cross(dd),
                          lambda t, rr=rr: rr * .52 * math.sin(math.pi * min(.999, t ** .62)) ** .7, (.35, .7), cup=-.06)
            ey.tube([q - nrm * .001, q + nrm * .003], [rr * .26, rr * .2], sides=6)
            st.tube([Vector((x, y, z0 + top * .6)), q], [.0014, .001], sides=3)
    lv.build('Flower_Leaf', P['box_flower_leaf' if tall_end else 'flower_leaf'], solid=.00105, group='Main', back_w=.3, rim_w=.04, rows=True, seen_w=3.)
    warm.build('Flower_Leaf_Sunlit', P['flower_leaf_tip'], solid=.00105, group='Main', back_w=.3, rim_w=.04, rows=True, seen_w=3.)
    st.build('Flower_Stem', P['stem'], group='Main', detail=1, rows=True)
    pw.build('Petal_White', P['petal_w'], solid=.001, group='Main', back_w=.5, rim_w=.04, rows=True, seen_w=2.)
    pp.build('Petal_Pink', P['box_petal_p' if tall_end else 'petal_p'], solid=.001, group='Main', back_w=.5, rim_w=.04, rows=True, seen_w=2.)
    coral.build('Petal_Coral', P['box_petal_c'], solid=.001, group='Main', back_w=.5, rim_w=.04, rows=True, seen_w=2.)
    ey.build('Flower_Eye', P['flower_eye'], group='Main', detail=1, rows=True)


def in_circle(c, r):
    def f(R):
        a = R.uniform(0, math.tau); rr = r * math.sqrt(R.random()); return (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2])
    return f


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
        ring = []
        for k in range(7):
            ang = k * math.tau / 7 + R.uniform(-.20, .20)
            reach = ri * R.uniform(.56, .77)
            ring.append((q[0] + reach * math.cos(ang), q[1] + .84 * reach * math.sin(ang), zs))
        scallions(P, R, [q] + ring, s=min(1.12, .50 + .43 * sc))
    elif plant in ('perilla', 'mint'):
        crown = (H * .95 if plant == 'perilla' else .17 * min(1.25, .8 + .25 * sc))
        herb(P, R, q, plant, r=ri, h=crown, n=11 if plant == 'perilla' and H < .2 else None)
    elif plant == 'flowers':
        region = in_circle(q, ri * .85)
        flowers(P, R, [region(R) for _ in range(int(10 + 8 * sc))], h=.149 * min(1.2, .8 + .25 * sc))
    elif plant == 'weeds':
        weeds(P, R, q, ri, zs, 4)
    return zs


def box_with(P, R, c, plant, L=.6, W=.2, H=.17):
    zs, (hx, hy) = planter_box(P, R, c, L=L, W=W, H=H)
    soil_top(P, R, c, 0, zs, rect=(hx, hy))
    q = (c[0], c[1], zs)
    if plant == 'flowers':
        tall_end = L >= .55
        low_shoots = ()
        if tall_end:
            points = [(q[0] + hx * (centre + R.uniform(-.092, .13) + (.18 if slot in (1, 5) else 0.)),
                       q[1] + hy * (row + R.uniform(-.11, .11)), zs)
                      for centre in (-.78, -.43, .04, .45)
                      for slot, row in enumerate((-.78, -.56, .53, -.31, .04, .34, .72))]
        else:
            columns, rows = 8, 3
            points = [(q[0] + hx * (2 * (i + R.uniform(.15, .85)) / columns - 1),
                       q[1] + hy * (2 * (j + R.uniform(.12, .88)) / rows - 1), zs)
                      for i in range(columns) for j in range(rows)]
            low_shoots = [(q[0] + hx * x, q[1] + hy * y, zs) for x, y in
                          ((-.72, -.86), (-.41, -.13), (-.14, -.90), (.07, .14), (.42, -.76), (.61, -.25))]
        flowers(P, R, points, h=.42 if tall_end else .20, front_rim=c[1] - W / 2, tall_end=tall_end, low_shoots=low_shoots)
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
    else:
        region = in_circle(q, ri * .85)
        flowers(P, R, [region(R) for _ in range(22)], h=.17)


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
    14: ('SillTrio', '窗台三盆（蔥、紫蘇、小花）', ('trio',)),
    15: ('GlazedScallion', '釉陶盆種蔥', ('pot', 'glazed', .26, 'scallion')),
}


def build_for(var):
    def build(P):
        R = random.Random(f'YP07_{var:02d}')
        spec = VAR[var][2]
        if spec[0] == 'pot': pot_with(P, R, (0., 0., 0.), spec[1], spec[2], spec[3])
        elif spec[0] == 'box': box_with(P, R, (0., 0., 0.), spec[1])
        elif spec[0] == 'tub': tub_with(P, R, (0., 0., 0.), spec[1])
        elif spec[0] == 'fallen':   # an empty pot knocked over on its side, a little soil spilled out of the mouth
            import bpy
            from mathutils import Matrix
            before = set(bpy.data.objects)
            H = .25; terracotta(P, R, (0., 0., 0.), H, broken=True)
            Rt = H * .52 * 1.05
            M = Matrix.Translation((0., -.02, Rt * .93)) @ Matrix.Rotation(math.radians(84), 4, 'X') @ Matrix.Translation((0., 0., -H / 2))
            for o in set(bpy.data.objects) - before: o.matrix_world = M @ o.matrix_world
            a = Acc()
            a.grid(lambda u, v: (-.13 + .26 * u, -.17 - .16 * v, .003 + .025 * math.sin(math.pi * u) * (1 - v) ** 1.5 + .004 * nz(u * 7, v * 7, 1.)), 10, 6)
            a.build('Spilled_Soil', P['soil'], group='Main')
            weeds(P, R, (0., -.2, 0.), .08, 0., 2)
            bpy.context.view_layer.update()
            from ti_pipeline import eval_bounds
            lo, hi = eval_bounds(S['parts'])
            shift = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
            for o in S['parts']:
                o.matrix_world = shift @ o.matrix_world
        else:
            sill = .014
            rbox('Sill_Plank', (0., .005, sill / 2), (SILL_LENGTH, .192, sill), P['plank'], r=.003, amp=.001, chips=1,
                 seed=5, div=.045, group='Main', flat='z')
            pot_with(P, R, (-.368, 0., sill), 'terra', .15, 'scallion')
            pot_with(P, R, (-.146, 0., sill), 'glazed', .174, 'perilla')
            box_with(P, R, (.229, 0., sill), 'flowers', L=.47, W=.165, H=.12)
        S['prop'] = dict(kind='yp07')
    return build


def checks(aid, check, cfg):
    import ti_pipeline as pl
    lo, hi = pl.eval_bounds([o for g, o in S['lods'][0].items()])
    d = hi - lo; m = max(d.x, d.y, d.z)
    trio = aid.startswith('YP07_14')
    design = [.94, 1.02] if trio else [.28, .70]
    check('prop_overall_size', design[0] <= m <= design[1], {'size_m': [round(v, 3) for v in d],
          'largest_m': round(m, 3), 'design_m': design, 'note': '三盆共用 0.95 m 窗台木板。' if trio else '尺寸含葉冠與花枝。'})
    return {'largest_m': round(m, 3)}


NOTE_HEAD = '盆栽（{zh}；三視圖 YP07-cand-4）：'
NOTE_BODY = {
    'terra': '素燒紅陶盆（圓肩平口，前緣有約 12–18 mm 缺角，盆腳有斑駁的橄欖色苔痕）',
    'glazed': '深褐釉陶盆（前緣有缺角，肩部光亮釉面帶冷色斑，盆身下方約四分之一斑駁露出暖色陶胎，盆腳有苔痕）',
    'broken': '素燒紅陶盆，口沿缺了一大塊',
    'box': '三層風化灰褐木板拼成的長木盒（0.60 × 0.20 × 0.17 m，板縫起伏約 3 mm，板角有缺口，正面木節有深裂紋，接縫和底緣留下潮痕和成片青苔）',
    'tub': '木片拼成、兩道竹箍的木盆（直徑 0.34 m）',
    'scallion': '種一叢叢扇形展開、彎度各異的粗蔥管，土面露出淡色蔥白',
    'perilla': '種紫蘇（雙峰高低錯落，朝前葉面可見鋸齒與分岔葉脈，翻起的葉片露出紫紅葉背）',
    'mint': '種薄荷（小葉）',
    'flowers': '種白色和粉紅色的五瓣小花',
    'herbs': '一頭紫蘇一頭薄荷',
    'weeds': '只有土和幾叢雜草',
    'fallen': '',
}


def note(var):
    name, zh, spec = VAR[var]
    if spec[0] == 'trio':
        return (NOTE_HEAD.format(zh=zh) + '0.95 m 長、14 mm 厚的窗台木板前緣比原先內縮 10 mm。板上依次擺著素燒紅陶蔥盆、雙峰紫蘇的深褐釉盆，'
                '以及 0.47 × 0.165 × 0.12 m 的風化木花槽。淡色蔥白露出土面，平口前有約 12–18 mm 的缺角。紫蘇峰下添有兩支短枝，'
                '朝前可見綠葉的鋸齒與分岔葉脈，間有紫紅葉背，釉盆下方露出暖色陶胎。花槽左側白花較低，右側鮭粉色花較高，短枝密生，幾枝垂過前緣。'
                '木板正面可見兩處深裂木節和淺色磨痕，底縫和角木腳留有零散苔斑。')
    if spec[0] == 'fallen': return NOTE_HEAD.format(zh=zh) + '一個破口的空素燒陶盆（高 0.25 m）側倒在地上，盆口灑出一小片土，長了兩叢雜草。'
    pot = spec[1] if spec[0] == 'pot' else spec[0]; plant = spec[-1]
    size = f'，高 {spec[2]:.2f} m' if spec[0] == 'pot' else ''
    if var == 3:
        return ('盆栽（長木盒種小花；概念圖 6 巷弄）：' + NOTE_BODY['box'] + '。四簇花枝由中層橫枝串連，右端最高離土約 0.42 m，左側展寬。'
                '粉紅與珊瑚色花朵、花苞和少數白花錯落成簇，窄葉由橄欖綠漸轉黃綠。五枝越過前框，其中數枝下垂約 8–12 cm。')
    planting = '；土面看得到。'
    return NOTE_HEAD.format(zh=zh) + NOTE_BODY[pot] + size + '，' + NOTE_BODY[plant] + planting


def register(ASSETS):
    common = dict(kind='yp07', palette=palette, tex=1024, ver='v001', ref='YP07/YP07-cand-4', slot='A1_QingxiVillage_PottedPlant', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']}, origin='footprint centre, z = 0 on the sill / ground', no_collision=True,
                  based_on='three-view YP07 (cand-4) and concept 2; clay, wood, bamboo and soil materials from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp07.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var, (name, zh, spec) in VAR.items():
        half_x, half_y, height = {2: (.34, .34, .67), 13: (.30, .30, .45), 14: (.52, .25, .44)}.get(var, (.36, .28, .66))
        box = ((-half_x, -half_y, 0.), (half_x, half_y, height))
        ASSETS[f'YP07_{var:02d}_{name}'] = dict(common, zh='盆栽：' + zh, build=build_for(var), box=box, limit=tuple(b - a for a, b in zip(*box)), note=note(var))
