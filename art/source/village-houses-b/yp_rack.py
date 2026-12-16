"""YP02 bamboo drying rack with clothes (work pack 2026-11-28 B-150h batch C: 竹三腳晾衣架與衣物 x8; frame 2.2 m high, 3 m span; concepts 6 and 2).
Concept 6 (the lane behind the gate): two crossed bamboo poles lashed at the crotch at each end, a third pole leaning in to steady them, a long
bamboo crossbar resting in the two crotches; a cream cloth and a dark indigo jacket hang folded over the bar, faded, creased in long folds.
Two tripods (crossed pair + third leg) carry a crossbar 3 m long whose top is about 2.13 m up; the pole tops stand 2.2 m. Hemp lashing at the
crotches. 2-3 faded garments draped over the bar: a cloth (sheet / towel), a short jacket hung by its shoulders with the sleeves laid
along the bar, wide trousers folded over at the crotch. Each garment is settled with Blender's cloth solver (drape()): pinned over the bar,
cut a little wider than it hangs so it gathers into its own folds, the bar a collider, self-collision on; then built as a thick sheet. Origin: bottom centre, front -Y; the bar runs along X. Collision: the six legs only
(the clothes hang above head height at their top and are not solid).
"""
import math, random
from mathutils import Vector
import bpy
import vl_mats
import mk_mats as mm
import cr_mats as cm
import ti_mats as tm
import fr_parts as FP
from cr_parts import sheet
from ti_core import S, torus, socket
from vh_court import along

GCOL = {   # faded garment colours (linear) with their stain colour; concept 6: undyed cream and indigo, plus brown and grey-blue
    'cream': ((.42, .37, .28), (.2, .15, .08)), 'indigo': ((.05, .062, .09), (.04, .04, .04)), 'greyblue': ((.15, .18, .21), (.08, .08, .07)),
    'brown': ((.21, .14, .085), (.1, .07, .04)), 'sage': ((.17, .18, .13), (.09, .08, .05)),
}
GCOL_ZH = dict(cream='米白', indigo='靛藍', greyblue='灰藍', brown='褐色', sage='灰綠')
KIND_ZH = dict(cloth='一塊布', jacket='一件短褂', trousers='一條寬褲')
VARIANTS = {
    'A': dict(span=3.0, age=.5, seed=201, clothes=[dict(k='cloth', x=-.55, W=.72, Lf=.62, Lb=.5, c='cream'), dict(k='jacket', x=.45, W=.56, Lf=.6, Lb=.62, c='indigo')]),
    'B': dict(span=3.05, age=.6, seed=202, clothes=[dict(k='cloth', x=-.75, W=.62, Lf=.55, Lb=.6, c='indigo'), dict(k='trousers', x=.05, W=.5, Lf=.3, Lb=.7, c='brown'),
                                                   dict(k='cloth', x=.8, W=.45, Lf=.38, Lb=.42, c='cream')]),
    'C': dict(span=2.95, age=.4, seed=203, clothes=[dict(k='jacket', x=-.45, W=.54, Lf=.58, Lb=.6, c='cream'), dict(k='trousers', x=.55, W=.52, Lf=.32, Lb=.72, c='indigo')]),
    'D': dict(span=3.0, age=.7, seed=204, clothes=[dict(k='cloth', x=-.2, W=1.15, Lf=.75, Lb=.7, c='greyblue', patch=True), dict(k='cloth', x=.85, W=.5, Lf=.5, Lb=.45, c='cream')]),
    'E': dict(span=3.1, age=.5, seed=205, clothes=[dict(k='trousers', x=-.9, W=.5, Lf=.3, Lb=.68, c='greyblue'), dict(k='jacket', x=0., W=.56, Lf=.6, Lb=.6, c='brown'),
                                                  dict(k='cloth', x=.9, W=.46, Lf=.45, Lb=.5, c='cream')]),
    'F': dict(span=2.9, age=.95, seed=206, clothes=[dict(k='cloth', x=-.5, W=.7, Lf=.6, Lb=.55, c='indigo', patch=True), dict(k='jacket', x=.5, W=.55, Lf=.6, Lb=.6, c='cream')]),
    'G': dict(span=3.0, age=.55, seed=207, clothes=[dict(k='cloth', x=-.85, W=.5, Lf=.5, Lb=.45, c='cream'), dict(k='cloth', x=-.15, W=.62, Lf=.66, Lb=.6, c='indigo'),
                                                   dict(k='trousers', x=.72, W=.5, Lf=.3, Lb=.7, c='brown')]),
    'H': dict(span=3.0, age=.2, seed=208, clothes=[dict(k='jacket', x=-.5, W=.56, Lf=.6, Lb=.6, c='indigo'), dict(k='cloth', x=.5, W=.68, Lf=.58, Lb=.62, c='sage')]),
}
H_TOP = 2.2           # pole tops (the work pack: frame 2.2 m high)
RP, RB = .024, .021   # leg and crossbar radii
SPREAD = .62          # crossed legs' feet at y = +-SPREAD
DROOP = False         # sleeves start straight out at shoulder height and the cloth solver lets them fall


def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


def garment_mat(name, base, fade=.35):
    """Washed, sun-faded cotton: soft large patches of fading (no hard-edged blotches), paler where the sun hits the fold over the bar,
    a fine plain-weave bump, slubs; the hem a little darker ('cuv' v near 0 or 1, from cr_parts.sheet)."""
    m, g = tm._new(name, 'Main', False)
    P = g.geo('Position')
    big = g.noise(P, 2.2, 3, .5); mid = g.noise(P, 9., 3, .5)
    slub = g.noise(g.vmath('MULTIPLY', P, (3., 3., 60.)), 12., 3, .55)
    t = g.math('ADD', g.math('MULTIPLY', big, .6), g.math('MULTIPLY', mid, .25)); t = g.math('ADD', t, g.math('MULTIPLY', slub, .15))
    pale = tuple(min(1, c * 1.45 + .03) for c in base)
    col = g.ramp(t, [(.3, tuple(c * .85 for c in base)), (.55, base), (.78, tuple(c + (q - c) * fade for c, q in zip(base, pale)))])
    sep = g.node('ShaderNodeSeparateXYZ'); g.link(g.attr('cuv'), sep.inputs[0])
    v = sep.outputs['Y']; dv = g.math('MINIMUM', v, g.math('SUBTRACT', 1., v))
    col = g.mix(g.math('MULTIPLY', g.maprange(dv, .03, .004), .4), col, tuple(c * .6 for c in base))
    fold = g.maprange(dv, .45, .5)                                   # the fold over the bar, where the sun bleaches it most
    col = g.mix(g.math('MULTIPLY', fold, fade * .6), col, pale)
    col = g.mul(1.0, col, g.ramp(g.ao(.04), [(0, (.45, .44, .46)), (1, (1, 1, 1))]))
    w1 = g.wave(P, 700., 1., 'BANDS', 'X', 1); w2 = g.wave(P, 700., 1., 'BANDS', 'Z', 1)
    h = g.math('ADD', g.math('MULTIPLY', g.math('ADD', w1, w2), .4), g.math('MULTIPLY', slub, .4))
    tm._finish(g, col, g.math('ADD', .88, g.math('MULTIPLY', mid, .06)), 0.0, g.bump(h, .12, .0006), sheen=.45, spec=.22)
    return m


def palette(v):
    V = VARIANTS[v]; a = V['age']
    P = vl_mats.palette('diligent')
    # old split-from-the-grove poles: grey-straw, greener when new (H), silver-grey when very old (F)
    P['pole'] = mm.bamboo('Rack_Bamboo', green=mix((.1, .1, .04), (.08, .075, .055), a), straw=mix((.26, .19, .08), (.19, .165, .12), a), ground_h=.15)
    P['twine'] = mm.hemp('Rack_Hemp', (.2, .15, .08), twist=200.0)
    for k in {c['c'] for c in V['clothes']}:
        base, stain = GCOL[k]
        P['g_' + k] = garment_mat(f'Cloth_{k.capitalize()}', base, fade=.25 if k == 'indigo' else .4)
    P['g_patch'] = garment_mat('Cloth_Patch', (.3, .25, .17), fade=.2)
    return P


# ------------------------------------------------------------------ bamboo
def culm(name, p0, p1, r, P, R, node_step=.36, skip=(), **kw):
    """A bamboo pole from p0 to p1 with raised nodes."""
    along(name, p0, p1, r, P['pole'], verts=14, grain='z', uvw=.9, **kw)
    a, b = Vector(p0), Vector(p1); L = (b - a).length; d = (b - a).normalized()
    rot = tuple(Vector((0, 0, 1)).rotation_difference(d).to_euler())
    t = node_step * (.35 + .4 * R.random())
    while t < L - .06:
        q = a + d * t
        if any(x0 <= q.x <= x1 for x0, x1 in skip): t += node_step * (.85 + .3 * R.random()); continue      # no node under a garment (it would poke through)
        torus(f'{name}_Node', tuple(q), r + .0012, .0036, P['pole'], rot=rot, major=14, minor=3, detail=1, grain='z', uvw=.5)
        t += node_step * (.85 + .3 * R.random())


def ring(name, c, axis, r, P, w=.0045):
    rot = tuple(Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()).to_euler())
    torus(name, tuple(c), r, w, P['twine'], rot=rot, major=20, minor=4, detail=1, grain='z', uvw=.4)


def tripod(P, R, xe, s_in):
    """Crossed pair in the y-z plane through x = xe, crossing at the crotch; a third leg leaning in from the inner side (s_in = +-1)."""
    a = math.atan2(SPREAD, 1.)                                  # placeholder, recomputed from the crotch height below
    # the bar rests in the V above the crossing: its centre is (RP + RB) / sin(alpha) above the crotch; pole tops 2.2 m
    hc = 1.94
    for _ in range(6):
        a = math.atan2(SPREAD, hc)
        zb = hc + (RP + RB) / math.sin(a)
        hc += (H_TOP - .085 - zb)                                # leave the pole tops 8.5 cm proud of the bar centre
    zb = hc + (RP + RB) / math.sin(a)
    ext = (H_TOP - hc) / math.cos(a)                             # length of each pole above the crotch
    legs = []
    for side, dx in ((-1, -RP), (1, RP)):                        # the two crossed poles touch at the crossing, one each side of it in x
        foot = Vector((xe + dx + R.uniform(-.01, .01), side * SPREAD, 0.))
        crotch = Vector((xe + dx, 0., hc))
        d = (crotch - foot).normalized(); top = crotch + d * ext
        culm('Rack_Leg', tuple(foot), tuple(top), RP * R.uniform(.95, 1.05), P, R)
        legs.append((foot, top))
    # the third leg: leans in from the inner side, its top against the crossing just under it
    foot3 = Vector((xe + s_in * .62, R.uniform(-.06, .06), 0.)); top3 = Vector((xe + s_in * (2 * RP + .003), 0., hc - .03))
    culm('Rack_Leg3', tuple(foot3), tuple(top3 + (top3 - foot3).normalized() * .07), RP * .9, P, R)
    legs.append((foot3, top3))
    # lashing: rings round the crossing (both poles), round the third leg's head, figure wraps round the bar each side of the crotch
    for k in range(4):
        ring('Rack_Lash', (xe, 0., hc - .03 + k * .011), (0, 0, 1), 2 * RP + .006, P)
    for k in range(3):
        ring('Rack_Lash', (xe + s_in * (2 * RP + .003), 0., hc - .075 + k * .011), (top3 - foot3), RP * .9 + .0045, P)
    for k in range(3):
        ring('Rack_Lash', (xe + (k - 1) * .012, 0., zb), (1, 0, 0), RB + .0045, P)
    return legs, zb


# ------------------------------------------------------------------ cloth
def drape(name, nu, nv, fn, keep, flat, pinned, xc, zb, x_span, sew=True, frames=130, seed=0):
    """Settle a garment with Blender's cloth solver instead of drawing its folds: the grid that cr_parts.sheet will build (the same kept
    faces) starts at the hand-shaped drape fn(u, v), its rest lengths come from the flat cut pattern flat(u, v) (a little wider than the
    drape, so the cloth gathers and buckles into its own folds), the band over the bar pinned, the bar a collider, self-collision on so
    the front and back halves (and a sleeve's two layers) hang against each other instead of through. Sleeves: each column's first and
    last kept vertex sewn together (the underarm seam), so a sleeve hangs as a flattened tube. Returns fn_sim(u, v) for sheet()."""
    used, faces = {}, []
    for j in range(nv):
        for i in range(nu):
            if keep and not keep((i + .5) / nu, (j + .5) / nv): continue
            q = []
            for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                if (a, b) not in used: used[(a, b)] = len(used)
                q.append(used[(a, b)])
            faces.append(tuple(q))
    keys = sorted(used, key=used.get)
    edges = []
    if sew:
        cols = {}
        for a, b in keys: cols.setdefault(a, []).append(b)
        for a, bs in cols.items():
            if max(bs) - min(bs) < nv - 2:                      # a sleeve column (it does not run hem to hem)
                edges.append((used[(a, min(bs))], used[(a, max(bs))]))
    me = bpy.data.meshes.new(name + '_Sim'); me.from_pydata([fn(a / nu, b / nv) for a, b in keys], edges, faces); me.update()
    ob = bpy.data.objects.new(name + '_Sim', me); bpy.context.scene.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name='Pin')
    for k in keys:
        w = pinned(k[0] / nu, k[1] / nv)
        if w > 0: vg.add([used[k]], w, 'REPLACE')
    # the bar as a collider (a plain cylinder, slightly longer than the garment)
    bm_ = bpy.data.meshes.new(name + '_Bar'); n = 32; V_, F_ = [], []
    for e in (-1, 1):
        for t in range(n):
            a = math.tau * t / n; V_.append((xc + e * x_span, RB * math.cos(a), zb + RB * math.sin(a)))
    F_ = [(t, (t + 1) % n, n + (t + 1) % n, n + t) for t in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    bm_.from_pydata(V_, [], F_); bm_.update()
    bar = bpy.data.objects.new(name + '_Bar', bm_); bpy.context.scene.collection.objects.link(bar)
    cm_ = bar.modifiers.new('Collision', 'COLLISION'); bar.collision.thickness_outer = .001; bar.collision.cloth_friction = 40.
    m = ob.modifiers.new('Cloth', 'CLOTH'); cs = m.settings; cc = m.collision_settings
    cs.quality = 8; cs.mass = .12; cs.air_damping = 2.5
    cs.tension_stiffness = 20.; cs.compression_stiffness = 20.; cs.shear_stiffness = 6.; cs.bending_stiffness = .35
    cs.tension_damping = 6.; cs.compression_damping = 6.; cs.shear_damping = 6.; cs.bending_damping = .6
    cs.vertex_group_mass = 'Pin'; cs.pin_stiffness = 5.
    cs.shrink_min = -(flat - 1.)                                  # rest lengths a little longer than the drape: it gathers and buckles
    if edges: cs.use_sewing_springs = True; cs.sewing_force_max = 6.
    cc.use_collision = True; cc.distance_min = .002; cc.use_self_collision = True; cc.self_distance_min = .0065; cc.collision_quality = 4
    cc.self_friction = 1.
    sc = bpy.context.scene; f0, f1 = sc.frame_start, sc.frame_end
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); em = e.to_mesh()
    pos = {k: tuple(em.vertices[used[k]].co) for k in keys}
    pins = [k for k in keys if pinned(k[0] / nu, k[1] / nv) >= 1.]
    print('DRAPE', name, len(keys), 'pins', len(pins), 'pin drift', round(max((Vector(pos[k]) - Vector(fn(k[0] / nu, k[1] / nv))).length for k in pins), 4),
          'mean drop', round(sum(fn(k[0] / nu, k[1] / nv)[2] - pos[k][2] for k in keys) / len(keys), 4))
    e.to_mesh_clear(); sc.frame_set(1); sc.frame_start, sc.frame_end = f0, f1
    for o_ in (ob, bar):
        d_ = o_.data; bpy.data.objects.remove(o_); bpy.data.meshes.remove(d_)

    def fn_sim(u, v):
        A, B = u * nu, v * nv; a0, b0 = math.floor(A + 1e-9), math.floor(B + 1e-9); fa, fb_ = A - a0, B - b0
        if fa < 1e-6 and fb_ < 1e-6 and (a0, b0) in pos: return pos[(a0, b0)]
        cs_ = [(a0, b0), (a0 + 1, b0), (a0, b0 + 1), (a0 + 1, b0 + 1)]
        if all(c in pos for c in cs_):
            w = [(1 - fa) * (1 - fb_), fa * (1 - fb_), (1 - fa) * fb_, fa * fb_]
            return tuple(sum(w[q] * pos[cs_[q]][k] for q in range(4)) for k in range(3))
        near = min(pos, key=lambda c: (c[0] - A) ** 2 + (c[1] - B) ** 2)
        d0 = Vector(pos[near]) - Vector(fn(near[0] / nu, near[1] / nv))
        return tuple(Vector(fn(u, v)) + d0)
    return fn_sim


def garment(P, R, G, zb, i):
    """One garment draped over the bar (axis x, top at zb + RB). Sheet coordinates: u across (x), v from the front hem (0, y < 0) up over the
    bar and down to the back hem (1)."""
    k = G['k']; xc, W, Lf, Lb = G['x'], G['W'], G['Lf'], G['Lb']
    ra = RB + .0042                                               # the cloth's mid-surface round the bar (half its thickness clear of it)
    arc = math.pi * ra; Lt = Lf + arc + Lb
    sl = .32 if k == 'jacket' else 0.                              # sleeves: each this long beyond the body, drooping
    Wt = W + 2 * sl
    # folds: per side three wavelengths with their own phases, their depth swelling and dying away across the width (not even pleats)
    FO = [[(R.uniform(.22, .32), .03, R.uniform(0, 6.3)), (R.uniform(.11, .15), .015, R.uniform(0, 6.3)), (R.uniform(.055, .075), .005, R.uniform(0, 6.3)),
           (R.uniform(.5, .8), 0., R.uniform(0, 6.3))] for _ in range(2)]
    lean = R.uniform(-.03, .03); hem = [R.uniform(0, 6.3), R.uniform(0, 6.3)]

    def fn(u, v):
        s = v * Lt; x0 = (u - .5) * Wt
        over = abs(x0) - W / 2                                    # > 0 out on a sleeve
        if s < Lf or s > Lf + arc:                                # hanging down the front (side -1) or the back (+1)
            side = -1 if s < Lf else 1; d = (Lf - s) if side < 0 else (s - Lf - arc); L = Lf if side < 0 else Lb
            f = d / L; fb = max(0., f)
            # (no drawn hem: an uneven hem and dropping corners come out of the cloth solver)
            q = 0 if side < 0 else 1
            fold = sum(a_ * math.sin(math.tau * x0 / l_ + p_) for l_, a_, p_ in FO[q][:3]) * (.55 + .45 * math.sin(math.tau * x0 / FO[q][3][0] + FO[q][3][2])) * fb ** .75
            y = side * (ra + .055 * fb ** 1.4 + .35 * fold * (1 if side > 0 else -1) + .006) + lean * fb   # shallow seed folds; the solver deepens them
            x = x0 * (1 - .05 * fb)
            if k == 'jacket' and side < 0 and x0 > 0: y -= .0035 * min(1., (Lf - s) / .03)   # the right front edge lies over the left (the opening)
            z = zb - d
            if over > 0 and DROOP:                                # a sleeve drawn drooping (off: the cloth solver lets it fall)
                # the whole sleeve panel turns down: its length along the droop, its width (d) across the sleeve, so the cuff opens
                # sideways instead of the panel being squashed into a sliver; the turn eases in over the first 8 cm (the armpit gusset)
                dr = math.radians(82); t = min(1., over / .08); t = t * t * (3 - 2 * t)
                nx, nz = math.sin(dr) * t, -(1 - t) + math.cos(dr) * t; nn = math.hypot(nx, nz); nx, nz = nx / nn, nz / nn
                dd = min(d, .14) * (1 - .2 * min(1., over / sl))         # the sleeve narrows to the cuff
                x = math.copysign(W / 2 * (1 - .05 * fb) + over * math.cos(dr) + dd * nx, x0); z = zb - over * math.sin(dr) + dd * nz
                y = side * (ra + .02 + .02 * min(1., over / sl) + .012 * math.sin(math.pi * dd / .14) + .006 * math.sin(over * 23 + hem[side > 0]) * math.sin(math.pi * dd / .14)) + lean * fb
            return (xc + x, y, z)
        th = -math.pi / 2 + math.pi * (s - Lf) / arc              # over the bar
        x = x0
        z = zb + ra * math.sin(math.pi * (s - Lf) / arc)
        y = -ra * math.cos(math.pi * (s - Lf) / arc)
        if over > 0 and DROOP:
            dr = math.radians(82); x = math.copysign(W / 2 + over * math.cos(dr), x0); z -= over * math.sin(dr)
            y = -(ra + .02) * math.cos(math.pi * (s - Lf) / arc)
        return (xc + x, y, z)

    sb0, sb1 = Lf / Lt, (Lf + arc) / Lt
    def keep(u, v):
        x0 = (u - .5) * Wt; s = v * Lt
        if k == 'jacket':
            if abs(x0) > W / 2:                                   # sleeves only near the shoulder line (sleeve width .3 front and back)
                ds = min(abs(s - Lf), abs(s - Lf - arc)) if not (Lf <= s <= Lf + arc) else 0.
                return ds < .14
        if k == 'trousers' and s > Lf + arc + .06:               # the legs, parted below the crotch, the gap opening to the hem
            d = (s - Lf - arc - .06) / max(.01, Lb - .06)
            if abs(x0) < .009: return False                        # (straight cut edges: a taper on the grid came out stepped)
        return True

    nu = max(24, int(Wt / .016)); nv = max(60, int(Lt / .016))
    gather = R.uniform(1.09, 1.12)                                # the cloth a little larger than its drawn drape: it gathers into folds as it settles
    def pinned(u, v):                                             # pin weight: full on the top of the bar, fading to nothing 3 cm down each side
        s = v * Lt
        if abs((u - .5) * Wt) > W / 2 + .03: return 0.            # (sleeves free)
        e = abs(s - (Lf + arc / 2)) - arc / 4                     # distance past the top half of the wrap
        return max(0., min(1., 1. - e / (arc / 4 + .03)))
    fn0 = fn
    fn = drape(f'Cloth_{i}', nu, nv, fn0, keep, gather, pinned, xc, zb, Wt / 2 + .2, sew=(k == 'jacket'), seed=i)
    o = sheet(f'Cloth_{i}', nu, nv, fn, P['g_' + G['c']], solid=.0055, keep=keep, grain='z', uvw=1.)
    if G.get('patch'):                                            # a sewn-on patch on the front, a little proud of the cloth
        pu, pv, pw, ph_ = R.uniform(.25, .6), R.uniform(.35, .6), .14, .12
        def pfn(u, v):
            uu = pu + (u - .5) * pw / Wt; vv = (pv * Lf + (v - .5) * ph_) / Lt
            p = Vector(fn(uu, vv)); e = 1e-3
            pa = Vector(fn(uu + e, vv)); pb = Vector(fn(uu, vv + e))
            n = (pa - p).cross(pb - p).normalized()
            if n.y > 0: n = -n
            return tuple(p + n * .0056)                 # clear of the cloth (its half thickness .00275 + the patch's .00075 + 2 mm)
        sheet(f'Cloth_{i}_Patch', 8, 8, pfn, P['g_patch'], solid=.0015, grain='z', detail=1, uvw=.4)
    return o


# ------------------------------------------------------------------ build
def build_yp02(P, v):
    V = VARIANTS[v]; R = random.Random(V['seed'])
    xe = V['span'] / 2 - .14
    legsL, zb = tripod(P, R, -xe, 1)
    legsR, _ = tripod(P, R, xe, -1)
    R.uniform(-.01, .01); R.uniform(-.004, .004)                  # (draws kept so the clothes' random stream is unchanged)
    bar0, bar1 = Vector((-V['span'] / 2, 0., zb)), Vector((V['span'] / 2, 0., zb))   # level: the clothes are draped round y = 0, z = zb
    culm('Rack_Bar', tuple(bar0), tuple(bar1), RB, P, R, node_step=.4,
         skip=[(G['x'] - G['W'] / 2 - (.32 if G['k'] == 'jacket' else 0.) - .03, G['x'] + G['W'] / 2 + (.32 if G['k'] == 'jacket' else 0.) + .03) for G in V['clothes']])
    for i, G in enumerate(V['clothes']):
        garment(P, R, G, zb, i)
    S['rack'] = dict(zb=zb, legs=legsL + legsR, span=V['span'], clothes=V['clothes'])
    for i, G in enumerate(V['clothes']):
        socket(f'Socket_Cloth_{i}', (G['x'], 0., zb + RB))
    V_, F_ = [], []
    for foot, top in legsL + legsR:                               # each leg a slanted square prism, 10 cm across
        def sec(c): return [(c.x - .05, c.y - .05, c.z), (c.x + .05, c.y - .05, c.z), (c.x + .05, c.y + .05, c.z), (c.x - .05, c.y + .05, c.z)]
        FP.hull_loft(V_, F_, [sec(foot), sec(top)])
    S['collision_mesh'] = (V_, F_)


def note(v):
    V = VARIANTS[v]
    cl = '、'.join(f'{GCOL_ZH[c["c"]]}{KIND_ZH[c["k"]]}' + ('（有補丁）' if c.get('patch') else '') for c in V['clothes'])
    age = '新砍的竹子，還帶青' if V['age'] < .3 else ('很舊，曬成銀灰' if V['age'] > .8 else '用了幾年的灰黃竹子')
    return (f'竹三腳晾衣架 {v}（概念圖 6 院牆後那副晾衣架）：兩端各兩根竹竿交叉、在交叉處用麻繩綁緊，再斜靠一根竹竿撐住，成一個三腳；'
            f'一根長竹竿架在兩個交叉口上，跨度 {V["span"]:.2f} m，竹竿頂高 2.2 m；{age}。'
            f'竿上搭著{cl}，都是褪色的舊布，對折掛在竿上；布料用布料模擬自然垂下，自己收出長長的直褶，短衫的袖子順著竹竿攤平。'
            '原點在底部中心，正面 -Y，橫竿沿 X。碰撞只有六根腳，衣服不擋人。')


def register(ASSETS):
    for v, V in VARIANTS.items():
        sp = V['span']
        ASSETS[f'YP02_DryingRack_{v}'] = dict(
            zh=f'竹三腳晾衣架 {v}', kind='rack', cond='diligent', palette=(lambda v=v: palette(v)), build=(lambda P, v=v: build_yp02(P, v)),
            limit=(sp + .05, 2 * SPREAD + .2, H_TOP + .05), tex=2048, ver='v001', box=((-sp / 2 - .03, -SPREAD - .1, 0.), (sp / 2 + .03, SPREAD + .1, H_TOP + .05)),
            ref='YP02/YP02-concept6', slot='A1_QingxiVillage_DryingRack', rebase_lowest=True, minTier='standard', clamp_max=.03, uv_shape='CONVEX',
            atlases={'Main': ['Main', 'Detail_Small']}, hidden_uvw_scale=.25,
            origin='bottom centre, front -Y; the crossbar along X; Socket_Cloth_<i> where each garment hangs',
            method='procedural mesh construction (art/source/village-houses-b/yp_rack.py: bamboo poles with nodes, hemp lashings, garments as draped '
                   'cloth sheets settled with the Blender cloth solver, pinned over the bar, folds from the solver); procedural shaders baked to one 2048 atlas (Main), one material',
            reference='art/references/YP02/ (crops of A1_concept_6_homes_lane drying rack and clothes)',
            based_on='new piece (work pack 2026-11-28 YP02); bamboo and hemp shaders from mk_mats, faded cotton shader garment_mat in yp_rack.py (built on ti_mats)', note=note(v))


def rack_checks(aid, check, cfg):
    from ti_core import S as S_
    from vl_checks import _bvh
    objs = list(S_['lods'][0].values()); xs, ys, zs = [], [], []
    for o in objs:
        M = o.matrix_world
        for vv in o.data.vertices:
            p = M @ vv.co; xs.append(p.x); ys.append(p.y); zs.append(p.z)
    top = max(zs); span = max(xs) - min(xs)
    check('frame_2.2m_high', abs(top - H_TOP) < .03, {'top_m': round(top, 3)})
    check('span_about_3m', 2.85 <= span <= 3.15, {'span_m': round(span, 3)})
    rk = S_['rack']; zb = rk['zb']
    body = _bvh(objs)
    h = body((0., 0., 3.), (0, 0, -1)) if not any(abs(c['x']) < .3 for c in rk['clothes']) else None
    n = len(rk['clothes'])
    check('two_or_three_garments', 2 <= n <= 3, {'garments': n})
    hem = []
    for c in rk['clothes']:
        hit = body((c['x'] + .1, -1.5, zb - c['Lf'] + .1), (0, 1, 0))      # 10 cm off the middle (a jacket's front opening is there)
        hem.append(round(zb - c['Lf'], 2))
        check(f'garment_{c["k"]}_at_{c["x"]:+.2f}_hangs_in_front', hit is not None and -.2 < hit[0].y < 0., {'first_hit_y_m': round(hit[0].y, 3) if hit else None})
    check('hems_above_knee_height', min(hem) > .9, {'hem_z_m': hem})
    out = {'top_m': round(top, 3), 'span_m': round(span, 3), 'bar_centre_m': round(zb, 3), 'hems_m': hem}
    if S_.get('collision_obj'):
        col = _bvh([S_['collision_obj']])
        foot = rk['legs'][0][0]
        a = col((foot.x, foot.y - 1., .3), (0, 1, 0)); free = col((0., -1.5, 1.), (0, 1, 0))
        check('collision_legs_only', a is not None and free is None, {'leg_hit': a is not None, 'under_bar_free': free is None})
    return out
