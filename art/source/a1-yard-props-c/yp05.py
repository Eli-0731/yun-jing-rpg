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
from cr_parts import rbox, between, xlash, lash, set_attr_list, set_float
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
import vh_wood as vw
import vh_court as vc

H = .45                      # seat top
ST = .105                    # seat thickness (a heavy slab, as the three-view)
LEG = (.097, .1)           # leg section (across x, across y)
SPLAY_X, SPLAY_Y = .06, .035 # how far each foot sits outside its top
V = {}


def _madd(g, a, b, c):
    return g.math('ADD', g.math('MULTIPLY', a, b), c)


def _wood_finish(m, kind, old=False):
    g = tm.G(m)
    color_in = g.n['OUT_COLOR'].inputs[0]
    rough_in = g.n['OUT_ROUGH'].inputs[0]
    color = color_in.links[0].from_socket
    pos, z, up, xyz = vw._p(g)
    x, y = xyz.outputs['X'], xyz.outputs['Y']
    grain, _ = tm._grain_coords(g)
    streak = g.noise(g.vmath('MULTIPLY', grain, (8., 120., 120.)), 1., 3, .66)
    fibre = g.noise(g.vmath('MULTIPLY', grain, (21., 310., 310.)), 1., 2, .6)
    rub = g.attr('bench_rub', 'Fac')
    rough = rough_in.links[0].from_socket
    if kind == 'seat':
        hx, hy, split = vw._sep(g, g.attr('bench_span'))
        xn = g.math('DIVIDE', x, hx)
        yn = g.math('DIVIDE', y, hy)
        top = g.maprange(up, .25, .92)
        broken_color = g.ramp(streak, [(.23, (.075, .033, .015)), (.48, (.18, .085, .04)), (.73, (.34, .18, .082))])
        if old:
            broken_color = g.mix(.62, broken_color, (.19, .152, .113))
        color = g.mix(.33, color, broken_color)
        fire = g.noise(g.vmath('MULTIPLY', grain, (14., 61., 61.)), 1., 4, .61)
        front_grain = g.math('MULTIPLY', g.maprange(up, .65, .03), g.maprange(fire, .42, .72))
        color = g.mix(g.math('MULTIPLY', front_grain, .82), color, (.084, .033, .015) if not old else (.069, .047, .032))
        oxidized = g.ramp(fire, [(.20, (.098, .040, .018)), (.52, (.207, .089, .039)), (.77, (.35, .172, .073))])
        if old:
            oxidized = g.mix(.58, oxidized, (.17, .136, .106))
        color = g.mix(g.math('MULTIPLY', top, .51), color, oxidized)
        patches = []
        for center, offset in ((-.47, -.11), (.46, .08)):
            d = g.vmath('LENGTH', vw._vec(g, g.math('MULTIPLY', g.math('SUBTRACT', xn, center), 3.9),
                                         g.math('MULTIPLY', g.math('SUBTRACT', yn, offset), .91), 0.))
            d = g.math('ADD', d, _madd(g, g.noise(pos, 18., 3, .62), .48, -.24))
            patches.append(g.maprange(d, 1.08, .20))
        polished = g.math('MULTIPLY', top, g.math('MAXIMUM', *patches))
        honey = g.ramp(streak, [(.28, (.40, .202, .076)), (.72, (.68, .42, .187))])
        if old:
            honey = g.mix(.58, honey, (.29, .213, .125))
        color = g.mix(g.math('MULTIPLY', polished, .88), color, honey)
        rough = _madd(g, polished, -.265, g.maprange(fibre, 0., 1., .608, .692))

        # The front check follows the corner and tapers out across the end grain.
        end = g.maprange(xn, .89, .984)
        around = g.math('MULTIPLY', end, g.math('MAXIMUM', 0., g.math('ADD', y, hy)))
        run = g.math('ADD', g.math('SUBTRACT', x, hx), around)
        jitter = _madd(g, g.noise(pos, 57., 2, .55), .004, -.002)
        line_z = g.math('ADD', g.maprange(run, -.40, .17, H - ST * .43, H - ST * .78), jitter)
        front = g.math('MAXIMUM', end, g.maprange(yn, -.83, -.98))
        seam = _check_mask(g, run, g.math('SUBTRACT', z, line_z), -.40, .165, .0031)
        branch_z = g.math('ADD', line_z, g.maprange(run, -.29, -.13, .013, 0.))
        branch = _check_mask(g, run, g.math('SUBTRACT', z, branch_z), -.30, -.124, .00165)
        check = g.math('MULTIPLY', g.math('MULTIPLY', split, front), g.math('MAXIMUM', seam, branch))
    elif kind == 'tenon':
        u, v, _ = vw._sep(g, g.attr('tenon_coord'))
        ring_r = g.vmath('LENGTH', vw._vec(g, g.math('SUBTRACT', u, .22), g.math('ADD', v, .14), 0.))
        rings = g.maprange(g.math('SINE', _madd(g, ring_r, 21., g.math('MULTIPLY', streak, 3.))), -.65, .86)
        sawn = g.mix(g.math('MULTIPLY', rings, .46), (.47, .236, .1), (.15, .068, .024))
        color = g.mix(g.maprange(up, .28, .94), color, sawn)
        check = 0.
    elif kind == 'leg':
        olive = g.noise(g.vmath('MULTIPLY', pos, (64., 64., 25.)), 1., 3, .65)
        stain_top = g.maprange(g.noise(pos, 31., 2, .55), .25, .72, .060, .090)
        below = g.maprange(g.math('SUBTRACT', stain_top, z), 0., .035)
        stain = g.math('MULTIPLY', below, g.maprange(olive, .35, .66))
        olive_color = g.ramp(olive, [(.30, (.076, .069, .025)), (.72, (.17, .17, .060))])
        color = g.mix(g.math('MULTIPLY', stain, .91), color, olive_color)
        rub = g.math('MULTIPLY', rub, g.maprange(z, .104, .018))
        grain_loss = g.maprange(streak, .53, .74)
        color = g.mix(g.math('MULTIPLY', grain_loss, .53), color, (.093, .040, .017) if not old else (.068, .042, .022))
        check = 0.
    else:
        marks = []
        for center, span, height in ((-.41, .18, .146), (-.10, .105, .158), (.32, .16, .145)):
            line = _madd(g, g.noise(pos, 63., 2, .6), .003, height - .0015)
            marks.append(_check_mask(g, x, g.math('SUBTRACT', z, line), center - span / 2, center + span / 2, .0018))
        check = g.math('MAXIMUM', g.math('MAXIMUM', marks[0], marks[1]), marks[2])
    scuff = g.math('MULTIPLY', rub, g.maprange(fibre, .32, .66, .43, 1.))
    pale = (.46, .30, .157) if old else (.58, .37, .164)
    color = g.mix(scuff, color, pale)
    color = g.mix(g.math('MULTIPLY', check, .88), color, (.048, .020, .009))
    g.link(color, color_in)
    g.link(rough, rough_in)
    if kind in ('seat', 'leg', 'stretcher'):
        normal = next(n for n in g.n if n.type == 'BSDF_PRINCIPLED').inputs['Normal']
        base = normal.links[0].from_socket
        base.node.inputs['Strength'].default_value = .38
        base.node.inputs['Distance'].default_value = .0019
        heights = g.math('SUBTRACT', _madd(g, streak, .57, g.math('MULTIPLY', fibre, .27)), check)
        g.link(g.bump(heights, .68, .0025, normal=base), normal)
    return m


def _check_mask(g, along, across, start, end, width):
    tip = g.math('MINIMUM', g.maprange(along, start, start + .085), g.maprange(along, end, end - .065))
    half_width = g.math('MULTIPLY', tip, width)
    d = g.math('SUBTRACT', half_width, g.math('ABSOLUTE', across))
    return g.math('MULTIPLY', tip, g.maprange(d, 0., .0011))


def palette():
    P = {}
    for suffix, old in (('', False), ('_old', True)):
        dark, light = ((.088, .054, .033), (.27, .17, .098)) if old else ((.13, .045, .016), (.36, .135, .048))
        weather = (.22, .18, .127) if old else (.25, .125, .062)
        for part, wear in (('seat', .56), ('leg', .58), ('stretcher', .66)):
            mat = vw.old_wood('Bench_' + part.title() + suffix, dark, light, weather=weather,
                              grey=.38 if old else .12, ground_h=0., period=.025 if part == 'seat' else .041,
                              checks=1.45 if part == 'seat' else 1.8, wear=wear)
            P[part + suffix] = _wood_finish(mat, part, old)
    P['new'] = vw.old_wood('Bench_New_Wood', (.13, .085, .045), (.33, .23, .13), weather=(.22, .2, .16), grey=.1, ground_h=0., checks=.3, wear=.35)
    P['leg_new'] = _wood_finish(vw.old_wood('Bench_Replacement_Leg', (.13, .085, .045), (.33, .23, .13),
                                           weather=(.22, .2, .16), grey=.1, ground_h=0., checks=.3, wear=.35), 'leg')
    P['wedge'] = vw.old_wood('Bench_Wedge', (.035, .022, .013), (.09, .055, .03), grey=.1, ground_h=0.)
    P['tenon'] = _wood_finish(vw.old_wood('Bench_Tenon', (.18, .073, .026), (.43, .222, .09),
                                         grey=.08, ground_h=0., wear=.82), 'tenon')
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
def _ramp(a, b, x):
    return min(1., max(0., (x - a) / (b - a)))


def _nick(x, center, span):
    return max(0., 1. - abs(x - center) / span)


def _tenon(P, R, top, index):
    rise, corner, angle, tilt, width, depth = (
        (.030, .0028, -.17, .057, .063, .069),
        (.025, .0021, .12, -.052, .061, .064),
        (.034, .0027, .24, -.071, .060, .072),
        (.028, .0024, -.10, .049, .066, .065),
    )[index]
    z0 = H - ST - .004
    z1 = H + rise
    mid = (z0 + z1) / 2
    tx, ty = top.x, top.y

    def trim(q):
        q.z += q.y * tilt + q.x * .027

    o = rbox('Tenon', (tx, ty, mid), (width, depth, z1 - z0), P['tenon'], r=corner,
             amp=.00065, taper=(.94, .91), skew=(.003 * (index - 1.5), -.002),
             div=.012, warp=trim, seed=R.randrange(99), group='Main', grain='z')
    set_attr_list(o, 'tenon_coord', [tuple((v.co.x / (width / 2), v.co.y / (depth / 2), 0.)) for v in o.data.vertices])
    shift = .003 * (index - 1.5)
    rbox('Tenon_Wedge', (tx + shift, ty - .002, z1 + .0004), (.005, depth * .84, .003),
         P['wedge'], r=.0008, amp=.00035, warp=trim, rot=(0., 0., angle),
         seed=R.randrange(99), group='Main', detail=1)


def bench(P, R, L, old=False, mend=False, crack=False, two=False):
    W = .34 if L > 1.5 else .3
    inset = .17 if L > 1.5 else .13
    seat_m = P['seat_old'] if old else P['seat']; leg_m = P['leg_old'] if old else P['leg']
    zt = H - ST / 2
    nicks = ((-.74, -1, .036, .004), (-.38, -1, .027, .0055), (.05, -1, .033, .0065),
             (.64, -1, .024, .0035), (-.53, 1, .033, .0045), (.29, 1, .028, .006))

    def slab(name, p, length, width, single):
        half_w = width / 2
        def wear(q):
            t = q.x / (length / 2)
            q.z -= .004 * (1 - t * t) * (q.z > 0)
            for center, side, span, depth in nicks:
                edge = _ramp(half_w - .046, half_w, side * q.y) * _ramp(.012, .042, q.z)
                t0 = center * length / 2
                cut = depth * _nick(q.x, t0, span) * edge
                q.y -= side * cut
                q.z -= cut * (.65 + .25 * (q.x > t0))
            if single and not crack:
                end = _ramp(.89, .984, t)
                run = q.x - length / 2 + end * max(0., q.y + half_w)
                line = ST * (.07 - .35 * _ramp(-.40, .17, run))
                depth = .004 * _ramp(-.40, -.315, run) * _ramp(.165, .1, run)
                bite = depth * max(0., 1. - abs(q.z - line) / .018)
                q.y += bite * (1. - end) * _ramp(-half_w * .83, -half_w, q.y)
                q.x -= bite * end

        o = rbox(name, p, (length, width, ST), seat_m, r=.026 if single else .013,
                 amp=.004 if single else .002, freq=4., chips=4 if old else 2,
                 seed=R.randrange(999), div=.017, warp=wear, group='Main')
        set_attr_list(o, 'bench_span', [(L / 2, W / 2, float(single and not crack))] * len(o.data.vertices))
        def rubbed(q):
            side = -1 if q.y < 0. else 1
            run = max((_nick(q.x, c * length / 2, span * 2.8) for c, sy, span, d in nicks if sy == side), default=0.)
            edge = _ramp(half_w - .041 - .008 * run, half_w - .021, abs(q.y))
            return edge * _ramp(.027 - .013 * run, .047, q.z) * (.29 + .70 * run)
        set_float(o, 'bench_rub', rubbed)

    if two:                                      # two planks side by side, a 6 mm gap
        for k, sy in enumerate((-1, 1)):
            slab(f'Seat_Plank_{k}', (R.uniform(-.006, .006), sy * (W / 4 + .002), zt),
                 L + R.uniform(-.02, .01), W / 2 - .006, False)
    else:
        slab('Seat', (0., 0., zt), L, W, True)
    if crack:                                    # a split run in from one end, held by two butterfly keys inlaid across it
        x0 = L / 2 - .32
        rbox('Seat_Crack', (x0 + .16, -.02, H - .002), (.34, .004, .012), P['wedge'], r=.001, seed=3, group='Main', detail=1)
        for k, x in enumerate((x0 + .06, x0 + .22)):
            from ti_core import extrude_profile
            bw = .05; pts = [(-bw / 2, -.022), (bw / 2, -.022), (bw * .2, 0.), (bw / 2, .022), (-bw / 2, .022), (-bw * .2, 0.)]
            extrude_profile('Seat_Key', [(px, py) for px, py in pts], .006, P['new'], plane='xy', p=(x, -.02, H - .0015), rot=(0, 0, math.pi / 2),
                            group='Main', detail=1)
    if not two and not crack:
        rbox('Seat_Split_Top', (-L / 2 + .09, .03, H - .0005), (.16, .0035, .003), P['wedge'], r=.001, seed=5, group='Main', detail=1)
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = Vector((sx * (L / 2 - inset), sy * (W / 2 - .06), H - ST))
            foot = Vector((top.x + sx * SPLAY_X, top.y + sy * SPLAY_Y, 0.))
            m = P['leg_new'] if (mend and sx > 0 and sy < 0) else leg_m
            a = foot; b = top + (top - foot).normalized() * .012                      # the leg shoulders 1.2 cm into the seat underside
            leg = between(f'Leg_{"LR"[sx > 0]}{"FB"[sy > 0]}', tuple(a), tuple(b), *LEG, m, r=.009, amp=.0019,
                          chips=2 if old else 1, seed=R.randrange(999), div=.016, group='Main')
            set_float(leg, 'bench_rub', lambda q: .94 * _ramp(.026, .045, abs(q.y)) * _ramp(.027, .046, abs(q.z)))
            center = top + (top - foot) * (ST / (H - ST) * .5)
            _tenon(P, R, center, len(legs))
            legs.append((sx, sy, foot, top))
    # stretchers: across each leg pair low down, and one long one along the middle tenoned through the cross ones
    zs, zl = .13, .15
    for sx in (-1, 1):
        f = [l for l in legs if l[0] == sx]
        p = [(l[2] + (l[3] - l[2]) * (zs / (H - ST))) for l in f]
        a = p[0] + (p[0] - p[1]).normalized() * .02; b = p[1] + (p[1] - p[0]).normalized() * .02
        between(f'Stretcher_End_{sx}', tuple(a), tuple(b), .04, .045, leg_m, r=.007, amp=.0015, chips=1, seed=R.randrange(999), div=.05, group='Main')
    xe = L / 2 - inset + SPLAY_X * (1 - zs / (H - ST)) + .025
    long_m = P['stretcher_old'] if old else P['stretcher']
    rail = between('Stretcher_Long', (-xe, 0., zl), (xe, 0., zl + R.uniform(-.004, .004)), .04, .056, long_m,
                   r=.007, amp=.0018, chips=1, seed=R.randrange(999), div=.019, group='Main')
    set_float(rail, 'bench_rub', lambda q: _ramp(.009, .018, abs(q.y)) * _ramp(.013, .025, q.z)
              * (.65 + .28 * math.sin(q.x * 21. + .7) ** 2))
    if mend:   # the cracked long stretcher bound with hemp at its middle
        xlash('Stretcher_Lash', (.08, 0., zl), (1, 0, 0), .028, (0, 0, 1), .028, .0035, P['twine'], seg=4, step=.02)
        lash('Stretcher_Bind', (.05, 0., zl), (1, 0, 0), .027, .06, .0035, P['twine'], turns=7, seg=4, step=.02)
    # a little moss and grass at the feet of the old ones
    for sx, sy, foot, top in legs:
        if old or (sx + sy) % 4 == 0:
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


NOTE = ('木長凳（{zh}；三視圖 YP05-cand-2）：長 {L} m、坐面高 0.45 m。坐板（{tw}）略凹，上面有兩處磨亮，圓邊局部有 3–7 mm 缺口；兩對方腳往外八字斜，'
        '腳底 6–9 cm 有斑駁的橄欖色痕跡。四個榫頭穿過坐板，露出約 25–34 mm，各有一道楔線；每對腳之間一根短橫撐，'
        '中間的長橫撐穿過短橫撐，上緣磨亮並有短乾裂。{ex}')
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
                                                 note=NOTE.format(zh=zh, L=L, tw='兩片' if kw.get('two') else '約 10.5 cm 厚', ex=EX[var]))
