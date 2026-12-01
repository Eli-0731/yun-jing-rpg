"""YP08 hanging strings, the rest of the 30 (work pack 2026-11-28 B-150h batch C; concepts 2 and 6): corn bunches, garlic braids,
bamboo hats (斗笠) and sieves (竹篩) hung on a nail. Chilli strings are in yp_strings.py.
Corn (CornBunch_A-F): ears hanging tip down from a knot of their own husks, peeled back up over the butt and gathered (concept 6, beside
  the chillies): kernels in rows on the ear (rows in the geometry, kernels baked into the normal map), husks pale straw.
Garlic (GarlicString_A-E): bulbs braided by their dried stems into a three-strand plait, root tufts under each bulb.
Hats (BambooHat_A-E): a woven split-bamboo cone with a knob on the crown, double rim hoops, hung brim-on by its hemp strap
  with the crown towards the viewer (-Y).
Sieves (Sieve_A-F): the BK01 shallow tray woven in geometry, hung upright on a hemp loop tied to the rim (concept 2's wall).
Herb bundles (HerbBundle_A-E): dried herbs hung upside down to dry (concept 3, right: a row of bundles on the stall's bar): cut stem ends up,
  tied tight with hemp, the stems fanning out below into a broom shape. A, E mugwort (leafy, drooping dried leaves; E older and yellower),
  B golden grain heads (beaded spikelets), C pale yellow and D purple floret clusters at the nodes, a few narrow leaves.
Origin: bottom centre (z = 0 at the lowest point), front -Y; Socket_Hang at the nail. No collision.
"""
import math, random
from mathutils import Vector, Matrix
import bpy
import vl_mats
import ti_mats as tm
import mk_mats as mm
from cr_parts import rope
from ti_core import S, mesh, torus, socket
from vh_court import along
import bk_weave as BW
import bk_baskets as BKB

CORN = {
    'A': dict(tiers=((3, .09), (2, .3)), L=.62, seed='CornA'),
    'B': dict(tiers=((3, .09),), L=.42, seed='CornB'),
    'C': dict(tiers=((2, .09), (2, .26)), L=.56, seed='CornC', tint=.4),
    'D': dict(tiers=((3, .09), (3, .31)), L=.7, seed='CornD'),
    'E': dict(tiers=((4, .1),), L=.44, seed='CornE', tint=.6),
    'F': dict(tiers=((2, .08),), L=.38, seed='CornF', old=True),
}
GARLIC = {
    'A': dict(L=.55, n=12, seed='GarA'),
    'B': dict(L=.42, n=8, seed='GarB'),
    'C': dict(L=.68, n=15, seed='GarC'),
    'D': dict(L=.5, n=10, seed='GarD', purple=.6),
    'E': dict(L=.6, n=13, seed='GarE', old=True),
}
HATS = {
    'A': dict(R=.29, h=.17, pitch=.016, age=.2, seed='HatA'),
    'B': dict(R=.3, h=.16, pitch=.017, age=.85, seed='HatB'),
    'C': dict(R=.28, h=.18, pitch=.016, age=.6, seed='HatC', mend=True),
    'D': dict(R=.24, h=.15, pitch=.015, age=.4, seed='HatD'),          # the small one (a child's); plain weave (twill crowded into a tangle towards a cone's crown)
    'E': dict(R=.32, h=.17, pitch=.018, age=.5, seed='HatE', oiled=True),
}
SIEVES = {
    'A': dict(rt=.25, H=.06, pitch=.018, age=.4, seed=41),
    'B': dict(rt=.3, H=.07, pitch=.02, age=.6, seed=42),
    'C': dict(rt=.2, H=.05, pitch=.015, age=.3, seed=43),
    'D': dict(rt=.34, H=.075, pitch=.024, age=.5, seed=44, open_=True),
    'E': dict(rt=.27, H=.065, pitch=.019, age=.9, seed=45, mend=True),
    'F': dict(rt=.32, H=.07, pitch=.021, age=.45, seed=46, twill=2),
}
HERB_BUNDLES = {   # kind, length loop top to the lowest leaf (m), stems, how far the broom spreads, seed
    'A': dict(kind='mugwort', L=.56, n=40, spread=.1, seed='HerbBA'),
    'B': dict(kind='spike', L=.54, n=34, spread=.095, seed='HerbBB'),
    'C': dict(kind='flower', L=.5, n=26, spread=.1, seed='HerbBC', colour='pale'),
    'D': dict(kind='flower', L=.52, n=24, spread=.11, seed='HerbBD', colour='purple'),
    'E': dict(kind='mugwort', L=.46, n=32, spread=.085, seed='HerbBE', old=True),
}
HB_ZH = dict(mugwort='乾艾草', spike='帶穗的乾草藥（穀精草一類）', flower='帶花的乾草藥（益母草一類）')


def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


# ------------------------------------------------------------------ materials
def corn_mat(name, base, rough=.42):
    """Dried corn kernels in rows: 'kuv' = (row round the ear, kernel along it), set per vertex by ear(); each kernel a rounded
    glossy cell, rows offset by half a kernel, dark creases between, a few paler or redder kernels."""
    m, g = tm._new(name, 'Main', False)
    K = g.attr('kuv'); sep = g.node('ShaderNodeSeparateXYZ'); g.link(K, sep.inputs[0])
    u, v = sep.outputs['X'], sep.outputs['Y']
    row = g.math('FLOOR', u)
    v2 = g.math('ADD', v, g.math('MULTIPLY', g.math('MODULO', row, 2.), .5))          # alternate rows half a kernel apart
    fu = g.math('SUBTRACT', g.math('MULTIPLY', g.math('FRACT', u), 2.), 1.)
    fv = g.math('SUBTRACT', g.math('MULTIPLY', g.math('FRACT', v2), 2.), 1.)
    dome = g.math('MULTIPLY', g.math('SUBTRACT', 1., g.math('POWER', g.math('ABSOLUTE', fu), 2.4)),
                  g.math('SUBTRACT', 1., g.math('POWER', g.math('ABSOLUTE', fv), 2.4)))
    crease = g.maprange(dome, 0., .25, 1., 0.)
    cx = g.node('ShaderNodeCombineXYZ'); g.link(row, cx.inputs[0]); g.link(g.math('FLOOR', v2), cx.inputs[1])
    pick = g.noise(g.vmath('MULTIPLY', cx.outputs[0], (3.1, 2.7, 1.)), 9., 1, .5)
    col = g.ramp(pick, [(.25, tuple(c * .8 for c in base)), (.5, base), (.72, tuple(min(1, c * 1.12) for c in base)),
                        (.85, (base[0] * 1.02, base[1] * .62, base[2] * .5))])
    col = g.mix(g.math('MULTIPLY', crease, .85), col, tuple(c * .22 for c in base))
    col = g.mul(1.0, col, g.ramp(g.ao(.015), [(0, (.4, .4, .4)), (1, (1, 1, 1))]))
    tm._finish(g, col, g.math('ADD', rough, g.math('MULTIPLY', crease, .4)), 0.0, g.bump(dome, .9, .0015))
    return m


def garlic_mat(name, purple=.3):
    """Papery garlic skin: off-white with fine streaks along the bulb, a purple blush on some cloves, darker at the root plate."""
    m, g = tm._new(name, 'Main', False)
    co, r = tm._grain_coords(g, (1.0, 1.0, 1.0))
    streak = g.noise(g.vmath('MULTIPLY', co, (2., 160., 160.)), 1.0, 3, .5)
    blush = g.noise(g.vmath('MULTIPLY', co, (6., 8., 8.)), 1.0, 2, .5)
    base = (.5, .45, .37)
    col = g.ramp(streak, [(.3, tuple(c * .82 for c in base)), (.7, base)])
    col = g.mix(g.math('MULTIPLY', g.maprange(blush, .45, .7), purple), col, (.33, .19, .24))
    col = g.mul(1.0, col, g.ramp(g.ao(.02), [(0, (.45, .42, .4)), (1, (1, 1, 1))]))
    tm._finish(g, col, .7, 0.0, g.bump(streak, .25, .0008), sheen=.3)
    return m


def palette_corn(v):
    V = CORN[v]; P = vl_mats.palette('diligent'); t = V.get('tint', 0.)
    base = mix((.62, .36, .045), (.58, .2, .03), t)          # golden yellow; tinted ones towards orange
    if V.get('old'): base = tuple(c * .8 for c in base)
    P['kernel'] = corn_mat('Corn_Kernel', base)
    P['kernel2'] = corn_mat('Corn_Kernel_Pale', mix(base, (.6, .45, .12), .4))
    straw = (.46, .37, .2) if not V.get('old') else (.36, .3, .19)
    P['husk'] = mm.bamboo('Corn_Husk', green=tuple(c * .92 for c in straw), straw=straw)
    P['twine'] = mm.hemp('String_Hemp', (.15, .11, .06), twist=220.0)
    return P


def palette_garlic(v):
    V = GARLIC[v]; P = vl_mats.palette('diligent')
    P['bulb'] = garlic_mat('Garlic_Skin', V.get('purple', .3))
    straw = (.36, .28, .14) if not V.get('old') else (.28, .23, .14)
    P['stem'] = mm.hemp('Garlic_Stem', straw, twist=60.0)
    P['root'] = mm.hemp('Garlic_Root', (.2, .16, .1), twist=400.0)
    P['twine'] = mm.hemp('String_Hemp', (.15, .11, .06), twist=220.0)
    return P


def palette_weave(age, oiled=False):
    P = vl_mats.palette('diligent')
    straw = mix((.36, .215, .075), (.2, .15, .085), age); green = mix((.23, .17, .05), (.14, .11, .065), age)
    if oiled: straw, green = (.17, .095, .04), (.13, .08, .035)        # tung-oiled: dark glossy brown
    P['strip'] = mm.bamboo('BK_Strip', green=green, straw=straw)
    P['strip_dark'] = mm.bamboo('BK_Strip_Inner', green=tuple(c * .8 for c in green), straw=tuple(c * .82 for c in straw))
    P['rim'] = mm.bamboo('BK_Rim', green=tuple(c * .75 for c in green), straw=tuple(c * .78 for c in straw))
    P['rattan'] = mm.hemp('BK_Rattan', mix((.2, .13, .055), (.13, .1, .065), age), twist=260.0)
    P['hemp'] = mm.hemp('BK_Hemp', (.15, .11, .06), twist=200.0)
    P['sheath'] = mm.bamboo('Hat_Sheath', green=(.09, .065, .03), straw=(.15, .1, .045))   # dried bamboo-sheath leaves under the weave
    return P


def palette_herb_bundle(v):
    import st_goods as SG                       # (st_goods imports this module: import here, not at the top)
    V = HERB_BUNDLES[v]; P = vl_mats.palette('diligent'); k = V['kind']
    stem = {'mugwort': (.15, .14, .055), 'spike': (.32, .24, .085), 'flower': (.14, .14, .06)}[k]
    if V.get('old'): stem = mix(stem, (.3, .24, .1), .5)
    P['stem'] = SG.streak_mat('Herb_Stem', stem, var=.3, bump=.3)          # dried green-straw stems (concept 3); straw-yellow for the spikes
    # dried mugwort: a dusty grey-green, paler and yellower than the fresh leaf; three tones mixed leaf by leaf
    lf = (.16, .19, .065) if not V.get('old') else (.22, .21, .075)
    P['leaf'] = SG.skin('Herb_Leaf_Dry', lf, rough=.82, noise=.4, scale=70., bump=.3)
    P['leaf2'] = SG.skin('Herb_Leaf_Pale', (.25, .24, .095), rough=.85, noise=.35, scale=70., bump=.3)
    P['leaf3'] = SG.skin('Herb_Leaf_Yellow', (.3, .26, .085), rough=.85, noise=.35, scale=70., bump=.3)    # leaves dried furthest, turning straw-yellow
    if k == 'spike':
        P['head'] = SG.streak_mat('Herb_Seed_Spike', (.5, .36, .08), var=.4, bump=.9, scale=(60., 60., 60.))        # golden grain heads (concept 3)
        P['head2'] = SG.streak_mat('Herb_Seed_Spike_Pale', (.6, .48, .16), var=.4, bump=.9, scale=(60., 60., 60.))
    if k == 'flower':
        c1, c2 = {'pale': ((.6, .47, .16), (.68, .57, .26)), 'purple': ((.3, .13, .28), (.42, .24, .4))}[V['colour']]
        P['head'] = SG.skin('Herb_Flower_Whorl', c1, rough=.85, noise=.4, scale=260., bump=.5)
        P['head2'] = SG.skin('Herb_Flower_Whorl_Pale', c2, rough=.85, noise=.4, scale=260., bump=.5)
    P['twine'] = mm.hemp('String_Hemp', (.15, .11, .06), twist=220.0)
    return P


# ------------------------------------------------------------------ shared
def loft(name, axis_pts, radius, NR, mat, R, lobes=0, lobe_amp=0., flat=1., ph=0., up=None, spin=0., **kw):
    """A closed lofted body along axis_pts (list of Vectors), radius(t) at t in 0..1, optional lobes round the section."""
    n = len(axis_pts); V, F = [], []
    up = up or Vector((0, 0, 1))
    for j, c in enumerate(axis_pts):
        t = j / (n - 1)
        a = (axis_pts[min(j + 1, n - 1)] - axis_pts[max(j - 1, 0)]).normalized()
        b = (up - a * up.dot(a)); b = b.normalized() if b.length > 1e-6 else Vector((1, 0, 0)); s = a.cross(b)
        r = radius(t)
        for i in range(NR):
            th = math.tau * i / NR + spin                  # spin: turns the section, so bundled stems do not lie face on face
            w = 1 + lobe_amp * math.cos(lobes * th + ph) if lobes else 1.
            V.append(tuple(c + (b * math.cos(th) * flat + s * math.sin(th)) * r * w))
    V.append(tuple(axis_pts[0])); V.append(tuple(axis_pts[-1])); i0, i1 = len(V) - 2, len(V) - 1
    for j in range(n - 1):
        for i in range(NR):
            a_, b_ = j * NR + i, j * NR + (i + 1) % NR
            F.append((a_, b_, b_ + NR, a_ + NR))
    for i in range(NR):
        F.append(((i + 1) % NR, i, i0)); F.append(((n - 1) * NR + i, (n - 1) * NR + (i + 1) % NR, i1))
    return mesh(name, V, F, mat, smooth=True, **kw)


def hang_loop(P, z_knot, z_top, mat, w=.022):
    rope('String_Loop', [(w * math.sin(a), .004 * math.cos(a * 3), z_knot + .015 + (z_top - z_knot - .023) * (1 - math.cos(a)) / 2) for a in
                         [math.pi * k / 14 for k in range(29)]], .0042, mat, ply=3, uvw=.6)


def to_ground(top_z):
    """Lowest point onto z = 0 (evaluated meshes), the nail socket at top_z (before the shift)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); zmin = 1e9
    for o in S['parts']:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        zmin = min([zmin] + [(e.matrix_world @ vv.co).z for vv in me.vertices]); e.to_mesh_clear()
    for o in S['parts']: o.location.z -= zmin
    for e in S['sockets'].values(): e.location.z -= zmin
    socket('Socket_Hang', (0., 0., top_z - zmin))
    S['prop'] = dict(kind='hang')


def stand_up():
    """Turn the whole piece +90 degrees about x so its up face (+z) faces the viewer (-Y): a hat or sieve hung flat against a wall.
    Woven ribbons carry their own grain vectors, so their mesh and vectors turn with them; other parts turn by their matrix."""
    M = Matrix.Rotation(math.pi / 2, 4, 'X'); M3 = M.to_3x3()
    bpy.context.view_layer.update()
    for o in S['parts']:
        if o.type != 'MESH': continue
        if o.get('grain_custom'):
            o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
            o.data.transform(M)
            for nm in ('gA', 'gB', 'gC'):
                at = o.data.attributes[nm]; vs = [0.] * (3 * len(at.data)); at.data.foreach_get('vector', vs)
                out = []
                for k in range(0, len(vs), 3): out += list(M3 @ Vector(vs[k:k + 3]))
                at.data.foreach_set('vector', out)
        else:
            o.matrix_world = M @ o.matrix_world
    for e in list(S['sockets'].values()): e.matrix_world = M @ e.matrix_world
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ corn
def ear(name, butt, d, L, r, P, R, pale=False):
    """One dried ear hanging from its butt along d: 14 kernel rows as ridges in the section, a blunt butt and a rounded tip."""
    d = d.normalized(); pts = [butt + d * (L * k / 16) for k in range(17)]
    prof = lambda t: r * (.86 + .14 * math.sin(math.pi * min(1, t * 2.2))) * (1 - .28 * t * t) * (math.sqrt(max(0., 1 - ((t - .9) / .1) ** 2)) if t > .9 else 1.) * (.86 + .14 * min(1, t * 8))
    NR = 28; ph = R.uniform(0, 6)
    o = loft(name, pts, prof, NR, P['kernel2'] if pale else P['kernel'], R, lobes=14, lobe_amp=.05, ph=ph, grain=tuple(d), uvw=1.)
    # kernel coordinates: 14 rows round the ear (one per ridge), one kernel every 8.5 mm along it
    me = o.data; at = me.attributes.new('kuv', 'FLOAT_VECTOR', 'POINT'); vals = []
    for vi in range(len(me.vertices)):
        if vi >= 17 * NR: vals += [0., 0., 0.]; continue
        j, i = divmod(vi, NR)
        vals += [14 * i / NR + ph / math.tau * 14 + .5, L * j / 16 / .0085, 0.]
    at.data.foreach_set('vector', vals)
    return o


def husk(name, root, knot, side, width, P, R, flare=.1, rise=.12):
    """A husk leaf pulled back from the ear's butt: up along the bunch to the knot, through it, then flaring out above it to a point.
    Tapering, slightly twisted and crinkled, thin."""
    n = 22; pts, nrm, ws = [], [], []
    tip = knot + side * flare + Vector((R.uniform(-.02, .02), R.uniform(-.015, .015), rise))
    tw = R.uniform(-.8, .8)
    s2 = side.cross(Vector((0, 0, 1))).normalized()
    for k in range(n + 1):
        t = k / n
        if t <= .6:
            q = t / .6; p = root.lerp(knot + side * .01, q ** .85) + side * (math.sin(math.pi * q) * .018)
        else:
            q = (t - .6) / .4; p = (knot + side * .01).lerp(tip, q) + Vector((0, 0, -.03 * q * q)) * (flare / .1)
        p = p + s2 * .004 * math.sin(t * 19 + tw * 3)
        a = tw * t
        nn = (side * math.cos(a) + s2 * math.sin(a)).normalized()
        pts.append(p); nrm.append(nn)
        ws.append(width * (1 - .45 * min(1, t / .6)) * (1 if t < .6 else max(.04, 1 - (t - .6) / .4) ** .7) * (.62 if .52 < t < .66 else 1))
    BW.ribbons(name, [(pts, nrm)], [ws], .0013, P['husk'], R, uvw=.7)


def build_corn(P, v):
    V = CORN[v]; R = random.Random(V['seed']); L = V['L']
    z_top = L; z_knot = L - .2
    rope('Corn_Hanger', [(0., 0., z_knot + .01), (.002, .002, z_knot + .09), (0., 0., z_top - .06)], .004, P['twine'], ply=3, uvw=.5)
    hang_loop(P, z_top - .07, z_top, P['twine'])
    knot = Vector((0, 0, z_knot - .02))
    for k in range(6): torus('Corn_Knot', (0., 0., z_knot - .045 + k * .0085), .021, .0045, P['twine'], major=14, minor=4, uvw=.5)
    n_items = 0
    for tier, (n, drop) in enumerate(V['tiers']):
        a0 = R.uniform(0, math.tau)
        for i in range(n):
            a = a0 + math.tau * i / n + R.uniform(-.3, .3)
            out = Vector((math.cos(a), math.sin(a) * .55, 0.))
            Le = R.uniform(.19, .24) * (1 - .06 * tier); re = R.uniform(.026, .031)
            butt = knot + out * (.034 + .012 * tier) + Vector((0, 0, -drop - R.uniform(0, .03)))
            d = (out * R.uniform(.12, .3) + Vector((0, 0, -1)))
            ear(f'Corn_Ear_{n_items}', butt, d, Le, re, P, R, pale=R.random() < .3)
            # husks: four or five pulled back from round the butt up into the knot
            nh = R.choice((5, 6))
            for h in range(nh):
                th = a + math.tau * h / nh + R.uniform(-.3, .3)
                side = Vector((math.cos(th), math.sin(th) * .6, 0.)).normalized()
                root = butt + side * (re * .85) + Vector((0, 0, .006))
                husk(f'Corn_Husk_{n_items}_{h}', root, knot + Vector((0, 0, R.uniform(-.006, .006))), side, R.uniform(.034, .046), P, R,
                     flare=R.uniform(.05, .11), rise=R.uniform(.08, .15))
            n_items += 1
    S['items'] = n_items
    to_ground(z_top)


# ------------------------------------------------------------------ garlic
def build_garlic(P, v):
    V = GARLIC[v]; R = random.Random(V['seed']); L = V['L']
    z_top = L; z_knot = L - .09
    hang_loop(P, z_knot, z_top, P['twine'], w=.02)
    for k in range(5): torus('Garlic_Knot', (0., 0., z_knot - .03 + k * .0085), .0135, .0045, P['twine'], major=14, minor=4, uvw=.5)
    zb = .1                                   # the plait from the knot down to zb
    A, Bm, w = .011, .007, math.tau / .07
    for k in range(3):
        ph = math.tau * k / 3
        pts = [(A * math.sin(w * z + ph), Bm * math.sin(2 * (w * z + ph)), z) for z in [z_knot + .002 - (z_knot + .002 - zb) * i / 60 for i in range(61)]]   # the plait's top bound inside the knot
        rope(f'Garlic_Plait_{k}', pts, .0075, P['stem'], ply=3, uvw=.5)
    n = V['n']; S['items'] = n
    for i in range(n):
        f = i / max(1, n - 1)
        z = z_knot - .07 - (z_knot - .07 - zb - .02) * f + R.uniform(-.008, .008)
        a = (i * 2.4 + R.uniform(-.4, .4)) % math.tau
        out = Vector((math.cos(a), math.sin(a) * .5, 0.)).normalized()
        rb = R.uniform(.026, .032) * (1.05 - .15 * f)
        c = Vector((0, 0, z)) + out * (.035 + rb * .6) + Vector((0, 0, -.025))
        neck = Vector((0, 0, z + .01)) + out * .006
        axis = (neck - c).normalized()
        bottom = c - axis * rb * .95
        pts = [bottom + axis * (rb * 1.75 * t) for t in [k / 14 for k in range(15)]]
        prof = lambda t, rb=rb: (rb * (.5 + .5 * math.sin(math.pi * min(1., t / .7) ** .62)) * (1 if t < .7 else max(.14, 1 - (t - .7) * 3.2))) if t > 0 else rb * .42
        loft(f'Garlic_Bulb_{i}', pts, prof, 20, P['bulb'], R, lobes=9, lobe_amp=.1, ph=R.uniform(0, 6), up=out, grain=tuple(axis), uvw=1.)
        along(f'Garlic_Neck_{i}', tuple(bottom + axis * rb * 1.7), tuple(neck), .0045, P['stem'], verts=6, bevel=0., grain=tuple(axis), uvw=.4)
        # root tuft: a shallow brush of dry roots under the bulb
        loft(f'Garlic_Root_{i}', [bottom + axis * .003 - axis * .0045 * k for k in range(3)], lambda t, rb=rb: rb * (.3 + .12 * t), 20, P['root'], R, lobes=10, lobe_amp=.22, up=out, grain=tuple(axis), detail=1, uvw=.3)
    # the plait's cut end below the last bulb, frayed
    along('Garlic_Tail', (0., 0., zb + .002), (.004, 0., zb - .045), .009, P['stem'], verts=8, bevel=0., grain='z', uvw=.4)
    to_ground(z_top)


# ------------------------------------------------------------------ hats
def build_hat(P, v):
    V = HATS[v]; R = random.Random(V['seed']); Rh, h = V['R'], V['h']
    # the cone, slightly concave like a Chinese 斗笠, woven from the brim to just under the crown knob
    B = BW.Body(lambda vv: Rh * (1 - vv) * (1 + .18 * vv * (1 - vv)) + .002, lambda vv: h * vv ** 1.15, 2., 1., 1.)
    v1 = .8; ns = max(40, int(B.perimeter(.35) / V['pitch'] / 2) * 2); nr = max(8, int((B.z(v1) - B.z(0)) / (V['pitch'] * .55)))
    tone = (.0, .9) if V['age'] < .7 else (.2, 1.)
    BW.wall('Hat_Weave', B, ns, nr, P['strip'], P['strip'], R, sw=V['pitch'] * .55, h=.0022, twill=V.get('twill', 1), tone=tone, v0=.02, v1=v1, stake_v1=.83, uvw=.6)
    lin = [Vector((0, 0, B.z(vv) - .0035)) for vv in [k / 20 for k in range(21)]]
    loft('Hat_Lining', lin, lambda t: max(.003, B.radius(t) - .0045 - .0035 * t), 64, P['sheath'], R, grain='z', uvw=.8)
    # crown: a solid split-bamboo cap over the converging stakes and a turned knob
    cap = [Vector((0, 0, B.z(.74) - .004)) + Vector((0, 0, (h - B.z(.74) + .012) * k / 8)) for k in range(9)]
    loft('Hat_Crown', cap, lambda t: B.radius(.74 + .26 * t) + .004 if t < .99 else .004, 24, P['rim'], R, grain='z', uvw=.5)
    loft('Hat_Knob', [Vector((0, 0, h + .006 + .03 * k / 6)) for k in range(7)], lambda t: .011 * math.sin(math.pi * (.15 + .85 * t)) + .004, 12, P['rim'], R, grain='z', uvw=.4)
    BW.hoop('Hat_RimOuter', B, 0., 0., P['rim'], out=.004, z=.003, k=96, rect=(.016, .005), R=R, uvw=.5)
    BW.hoop('Hat_RimInner', B, 0., 0., P['rim'], out=-.004, z=.003, k=96, rect=(.014, .005), R=R, uvw=.5)
    n_l = int(B.perimeter(0.) / .1); lash = []
    for i in range(n_l):
        if V.get('mend') and .55 < i / n_l < .68: continue
        p0, nn = B.at(i / n_l, 0.); T = (B.at(i / n_l + .002, 0.)[0] - B.at(i / n_l - .002, 0.)[0]).normalized()
        lash.append((Vector((p0.x, p0.y, .003)), (T, math.atan2(T.y, T.x))))
    BW.wraps('Hat_Lash', [c for c, _ in lash], [a for _, a in lash], .0105, .0016, P['rattan'], turns=2, detail=1, grain='z', uvw=.3)
    if V.get('mend'):
        for k in range(10):
            u = .55 + .13 * k / 9; p0, nn = B.at(u, 0.); T = (B.at(u + .002, 0.)[0] - B.at(u - .002, 0.)[0]).normalized()
            torus('Hat_Mend', (p0.x, p0.y, .003), .0115, .0019, P['hemp'], rot=(math.pi / 2, 0, math.atan2(T.y, T.x) - math.pi / 2), major=12, minor=4, grain='z', uvw=.3)
    stand_up()                                # crown towards -Y, brim upright against the wall; the brim's top at z = +Rh
    # the strap: a hemp cord tied at two points of the brim, its middle over the nail above the brim
    zt = Rh + .07
    for sx in (-1, 1):
        a = math.pi / 2 + sx * .55
        p0 = Vector((Rh * math.cos(a), .004, Rh * math.sin(a)))
        pts = [p0.lerp(Vector((sx * .012, .02, zt)), k / 10) + Vector((0, .012 * math.sin(math.pi * k / 10), 0)) for k in range(11)]
        rope(f'Hat_Strap_{sx}', [tuple(q) for q in pts], .0032, P['hemp'], ply=3, uvw=.5)
        for s in range(3): torus('Hat_StrapTie', tuple(p0 + Vector((0, 0, (s - 1) * .007))), .007, .0018, P['hemp'], rot=(0, 0, 0), major=10, minor=4, detail=1, grain='z', uvw=.3)
    torus('Hat_StrapKnot', (0., .02, zt - .006), .008, .0035, P['hemp'], rot=(math.pi / 2, 0, 0), major=12, minor=5, uvw=.3)
    S['items'] = 1; S['hat'] = dict(stakes=ns, weavers=nr)
    to_ground(zt + .006)


# ------------------------------------------------------------------ sieves
def build_sieve(P, v):
    V = dict(SIEVES[v]); V['kind'] = 'tray'; R = random.Random(V['seed'])
    S['bk'] = dict(kind='tray')
    BKB.build_tray(P, 'Sieve_' + v, V, R)
    e = S['sockets'].pop('Socket_Goods', None)
    if e: bpy.data.objects.remove(e)
    stand_up()                                # the woven face towards -Y, rim top at z = +rt
    rt = V['rt']; zt = rt + .06
    pts = [(.03 * math.sin(a), -.002 + .006 * math.sin(a), rt + .004 + (zt - rt) * (1 - math.cos(a)) / 2) for a in [math.pi * k / 16 for k in range(33)]]
    rope('Sieve_Loop', pts, .0038, P['hemp'], ply=3, uvw=.5)
    for sx in (-1, 1):
        for s in range(3):
            torus('Sieve_LoopTie', (sx * .03 + (s - 1) * .0075 * sx, -.002, rt - .004), .011, .0018, P['hemp'], rot=(0, math.pi / 2, 0), major=12, minor=4, detail=1, grain='x', uvw=.3)
    S['items'] = 1
    to_ground(zt + .004)


# ------------------------------------------------------------------ herb bundles
def build_herb_bundle(P, v):
    """Stems packed sunflower-fashion at the tie (neighbours just touch), cut ends a few cm above it; below the tie each stem runs down
    and out along its own bearing, so the bundle opens into a broom. Leaves: pinnate dried mugwort leaves, ribbons with lobed edges,
    drooping out and down from the lower three quarters of each stem."""
    V = HERB_BUNDLES[v]; R = random.Random(V['seed']); L = V['L']; n = V['n']
    z_top = L; zt = L - .085                                     # loop top; the tie
    r_s = .0019
    rb = r_s * 2 * math.sqrt(n / math.pi) * 1.08                  # packed bundle radius at the tie
    hang_loop(P, zt + .004, z_top, P['twine'], w=rb + .012)
    for k in range(5):
        torus('Herb_Tie', (0., 0., zt - .012 + k * .006), rb + .0032, .0028, P['twine'], major=20, minor=5, uvw=.4)
    S['items'] = n
    low = 1e9
    for i in range(n):
        a = i * 2.39996 + R.uniform(-.15, .15); rr = rb * math.sqrt((i + .5) / n)
        c0 = Vector((rr * math.cos(a), rr * math.sin(a), 0.))
        out = Vector((math.cos(a), math.sin(a) * .8, 0.))        # the broom a little flatter front to back (it hangs against the bar)
        Ls = R.uniform(.72, 1.) * (zt - .05)                    # stem length below the tie; tips at different heights
        spread = V['spread'] * R.uniform(.55, 1.15) * (.35 + .65 * rr / rb)
        top = R.uniform(.025, .05)                              # cut stub above the tie
        def at(t, c0=c0, out=out, Ls=Ls, spread=spread, top=top):
            # t 0 the cut end, t 1 the tip; tie at t = top / (top + Ls)
            s_ = t * (top + Ls) - top                            # metres below the tie (negative: above)
            f = max(0., s_) / Ls
            pinch = .9 if s_ < 0 else 1.
            return Vector((0, 0, zt - s_)) + c0 * pinch + out * (spread * f ** 1.25 + (-.004 * s_ / top if s_ < 0 else 0.))
        pts = [at(q / 12) for q in range(13)]
        loft(f'Herb_Stem_{i}', pts, lambda t: r_s * (1 - .45 * t), 5, P['stem'], R, spin=i * 2.39996, grain='z', uvw=.5)
        low = min(low, pts[-1].z)
        # leaves all down the stem below a short bare stretch under the tie; hung upside down, the leaves that grew up the stem now
        # point down along it, a little out from it, smaller towards the tip (the top of the plant). Spikes and flowers: a few
        # narrow leaves only, high on the stem (the plant's lower leaves)
        kind = V['kind']; mug = kind == 'mugwort'
        nl = R.randint(9, 12) if mug else (R.randint(1, 3) if kind == 'flower' else R.randint(2, 4))
        for j in range(nl):
            t = (.16 + .82 * (j + R.uniform(.1, .9)) / nl) if mug else R.uniform(.12, .5 if kind == 'flower' else .34); p = at(t)
            tang = (at(min(1, t + .02)) - at(max(0, t - .02))).normalized()
            side = Vector((-out.y, out.x, 0.)) * (1 if j % 2 else -1)
            d = (tang + out * R.uniform(.2, .55) + side * R.uniform(.1, .35)).normalized()
            Ll = R.uniform(.028, .045) * (1.2 - .45 * t); ns = 6
            nrm = d.cross(Vector((0, 0, 1))).normalized().cross(d).normalized()
            tw = Vector((R.uniform(-.5, .5), R.uniform(-.5, .5), R.uniform(-.3, .3)))
            lp, ln, ws = [], [], []
            for q in range(ns + 1):
                u = q / ns
                curl = out * (.18 * Ll * math.sin(math.pi * u))                        # the blade bows out from the stem as it dried
                lp.append(p + d * (Ll * u) + curl + Vector((0, 0, -.25 * Ll * u * u)))      # dried leaves curl down
                ln.append((nrm + tw * u + d * (.9 * u * u * (1 if j % 3 else -1))).normalized())   # and the blade twists along its length
                lobe = .3 + .7 * abs(math.sin(math.pi * u * 2.5 + .3))                # deeply cut pinnate lobes along the edge
                ws.append(.001 + (.011 if mug else .006) * math.sin(math.pi * min(1., u * 1.15)) ** .9 * (1 - u) ** .35 * (lobe if mug else 1.))
            q_ = R.random() if not V.get('old') else R.uniform(.35, 1.)          # E: more of the yellowed tones
            BW.ribbons(f'Herb_Leaf_{i}_{j}', [(lp, ln)], [ws], .0009, P['leaf'] if q_ < .55 else (P['leaf2'] if q_ < .85 else P['leaf3']), R, detail=1, uvw=.35)
            low = min(low, min(q.z for q in lp))
        if kind == 'spike':                    # a grain head: slender beaded spikelets packed close along the lower stem, leaning a little
            nsk = R.randint(9, 12)             # out and down, all round it; a long drooping beaded head at the tip
            for j in range(nsk + 1):
                tip = j == nsk
                t = 1. if tip else .5 + .47 * (j + R.uniform(.1, .9)) / nsk; p = at(t)
                if tip: p = p - (at(1.) - at(.97)).normalized() * .004
                tang = (at(min(1, t + .02)) - at(max(0, t - .03))).normalized()
                ang = j * 2.39996 + i
                side = Vector((-out.y, out.x, 0.))
                d = tang if tip else (tang + (out * math.cos(ang) + side * math.sin(ang)) * R.uniform(.35, .6)).normalized()
                Lk = R.uniform(.05, .07) if tip else R.uniform(.016, .028); rk = R.uniform(.0025, .0031) * (1.25 if tip else 1.)
                nb = 7 if tip else 5
                sp = [p + d * (Lk * q / nb) + Vector((0, 0, -.1 * Lk * (q / nb) ** 2)) for q in range(nb + 1)]
                # beaded: the grains swell the outline in rows along the spikelet
                loft(f'Herb_Spike_{i}_{j}', sp, lambda t, r=rk, nb=nb: r * (.62 + .38 * abs(math.sin(math.pi * t * nb / 2))) * (1 - .5 * t) * min(1., 4 * t + .35) + .0004, 5,
                     P['head'] if R.random() < .6 else P['head2'], R, lobes=5, lobe_amp=.3, ph=R.uniform(0, 6), spin=R.uniform(0, 6.3), grain='z', detail=1, uvw=.4)
                low = min(low, min(q.z for q in sp))
        if kind == 'flower':                   # at each node a ring of small florets on short stalks, smaller towards the tip; a cluster at the tip
            nw = R.randint(5, 7)
            side = Vector((-out.y, out.x, 0.))
            for j in range(nw + 1):
                tip = j == nw
                t = 1. if tip else .3 + .64 * (j + R.uniform(.15, .85)) / nw; p = at(t)
                tang = (at(min(1, t + .02)) - at(max(0, t - .03))).normalized()
                nf = R.randint(3, 5) if tip else R.randint(2, 3)
                for k in range(nf):
                    ang = math.tau * k / nf + j * 1.1 + R.uniform(-.3, .3)
                    rad = (out * math.cos(ang) + side * math.sin(ang)).normalized()
                    if tip and k == 0: d = tang
                    else: d = (tang * R.uniform(.35, .8) + rad).normalized()
                    q0 = p + d * R.uniform(.001, .0025) + (tang * R.uniform(-.006, .002) if tip else Vector())
                    hf = R.uniform(.009, .013) * (1.1 - .25 * t); rf = hf * R.uniform(.4, .48)
                    fp = [q0 + d * (hf * q / 3) for q in range(4)]
                    # a bell: narrow at the stalk, widest two thirds out, the four petal lobes closing over the mouth
                    loft(f'Herb_Floret_{i}_{j}_{k}', fp, lambda t, r=rf: r * (.25 + .75 * math.sin(math.pi * min(1., .1 + .75 * t)) ** .8) * (1 - .55 * max(0., t - .75) / .25) + .0003, 8,
                         P['head'] if R.random() < .6 else P['head2'], R, lobes=4, lobe_amp=.38, ph=R.uniform(0, 6), spin=R.uniform(0, 6.3), grain='z', detail=1, uvw=.4)
                    low = min(low, min(q.z for q in fp) - rf)
        # a few tip leaves, small, clustered at the stem tip (mugwort only)
        for j in range(R.randint(2, 4) if mug else 0):
            p = pts[-1]; d = ((pts[-1] - pts[-2]).normalized() + Vector((R.uniform(-.7, .7), R.uniform(-.7, .7), 0.))).normalized()
            Ll = R.uniform(.018, .03); ns = 5
            nrm = d.cross(Vector((0, 0, 1))).normalized().cross(d).normalized()
            lp = [p + d * (Ll * q / ns) + Vector((0, 0, -.3 * Ll * (q / ns) ** 2)) for q in range(ns + 1)]
            BW.ribbons(f'Herb_TipLeaf_{i}_{j}', [(lp, [nrm] * (ns + 1))],
                       [[.001 + .007 * math.sin(math.pi * min(1., q / ns * 1.2)) ** .8 * (1 - q / ns) ** .3 for q in range(ns + 1)]], .0008, P['leaf2'], R, detail=1, uvw=.3)
    to_ground(z_top)


# ------------------------------------------------------------------ register
def note_corn(v):
    V = CORN[v]; n = sum(a for a, _ in V['tiers'])
    tiers = '上下兩層' if len(V['tiers']) > 1 else '一層'
    return (f'玉米串 {v}（長約 {V["Lx"] - .03:.2f} m，{n} 穗{tiers}；概念圖 6 院門旁辣椒串右邊那串）：每穗乾玉米尖端朝下，自己的苞葉往上翻過穗柄、'
            '收到頂上用麻繩紮成一束；穗上十四行玉米粒的起伏做在形狀上，一粒一粒的圓粒烘在法線貼圖；苞葉是淡麥稈色的薄片，往外微捲。'
            + ('這串是去年的，顏色較暗。' if V.get('old') else '') + '原點在最下面穗尖正下方（z = 0），Socket_Hang 在繩圈頂端。沒有碰撞。')


def note_garlic(v):
    V = GARLIC[v]
    return (f'蒜串 {v}（長約 {V["L"]:.2f} m，{V["n"]} 顆；概念圖 2 攤位垂簾下的掛串）：乾蒜莖編成三股辮，蒜頭左右交錯掛在辮子上，'
            '每顆有八瓣的起伏、白色帶細紋的蒜皮' + ('、紫色較多' if V.get('purple', .3) > .5 else '、少數帶淡紫') + '，底下一小撮乾根；'
            '頂上麻繩紮住、繩圈掛在釘子上。原點在最低點正下方（z = 0），Socket_Hang 在繩圈頂端。沒有碰撞。')


def note_hat(v):
    V = HATS[v]
    look = '新的、帶青' if V['age'] < .25 else ('舊而發灰' if V['age'] > .7 else '蜜黃')
    if V.get('oiled'): look = '刷過桐油、深褐發亮'
    return (f'斗笠 {v}（直徑約 {2 * V["R"]:.2f} m，{look}；概念圖 2 右上掛在牆上的那頂）：竹篾編成微凹的圓錐，編紋上下交錯做在形狀上，'
            '頂上一個竹製帽頂、圓頭；笠沿內外兩道扁竹箍、藤條纏綁' + ('，有一段笠沿用新麻繩補紮' if V.get('mend') else '')
            + ('，斜紋編' if V.get('twill') else '') + '。用帽帶掛在釘子上、帽頂朝外（-Y）。原點在最低點正下方，Socket_Hang 在帽帶結上。沒有碰撞。')


def note_sieve(v):
    V = SIEVES[v]
    return (f'竹篩 {v}（直徑約 {2 * V["rt"]:.2f} m；概念圖 2、6 掛在牆上的圓竹篩）：和 BK01 淺竹盤同一種做法，竹片十字交錯編在形狀上，'
            '口沿內外兩道竹箍、藤條纏綁，底下十字竹撐；' + ('疏眼、竹片間留縫；' if V.get('open_') else '') + ('斜紋編；' if V.get('twill') else '')
            + ('口沿一段用新麻繩補紮；' if V.get('mend') else '') + '直立掛在牆上，口沿頂端綁一個麻繩圈掛釘子，篩面朝外（-Y）。原點在最低點正下方，Socket_Hang 在繩圈頂端。沒有碰撞。')


def note_herb_bundle(v):
    V = HERB_BUNDLES[v]; k = V['kind']
    body = {'mugwort': '乾掉的羽狀葉從紮口下不遠一路長到尖端，順著莖往下垂、略往外翻（灰綠、淡綠，幾片偏麥稈黃）'
                       + ('；這束乾得比較久，偏黃的葉子比較多' if V.get('old') else ''),
            'spike': '莖是麥稈黃，下半段密密長著九到十二根貼著莖、略往外斜的細穗，尖端一根較長、往下垂的穗，穗面一節一節的穀粒起伏做在形狀上；上段幾片細長乾葉',
            'flower': ('淡黃' if V.get('colour') == 'pale' else '紫') + '色的小花，每個節上兩三朵圍著莖，從莖的上段一路長到尖端，尖端一小簇；每朵是四瓣收口的小鐘形；上段一兩片細長乾葉'}[k]
    return (f'倒掛藥草束 {v}（長約 {V["L"]:.2f} m，約 {V["n"]} 枝{HB_ZH[k]}；概念圖 3 右側攤位橫桿下那一排倒掛的藥草）：莖的切口朝上，'
            '在上面用麻繩紮緊，一個麻繩圈掛在釘子或吊環上；紮口以下每枝莖各自往外、往下散開，整束像一把倒過來的掃帚；'
            + body + '。原點在最低點正下方（z = 0），Socket_Hang 在繩圈頂端。沒有碰撞。')


def register(ASSETS):
    common = dict(kind='hang', cond='diligent', tex=1024, ver='v001', slot='A1_QingxiVillage_HangingString', minTier='standard', clamp_max=.03,
                  uv_shape='CONVEX', atlases={'Main': ['Main', 'Detail_Small']}, hidden_uvw_scale=.25, no_collision=True, rebase_lowest=True,
                  origin='bottom centre (z = 0 at the lowest point), front -Y; Socket_Hang at the nail',
                  reference='art/references/YP08/ (crops of A1_concept_6_homes_lane and A1_concept_2_entry)')
    for v, V in CORN.items():
        n = sum(a for a, _ in V['tiers'])
        V['Lx'] = Lx = .2 + max(d for _, d in V['tiers']) + .27        # knot .2 under the loop top, the lowest tier's drop, an ear
        ASSETS[f'YP08_CornBunch_{v}'] = dict(common, zh=f'玉米串 {v}', palette=(lambda v=v: palette_corn(v)), build=(lambda P, v=v: build_corn(P, v)),
            limit=(.4, .3, Lx + .03), box=((-.2, -.15, 0.), (.2, .15, Lx + .03)), ref='YP08/YP08-concept6', hang_len=(Lx - .09, Lx + .03), min_count=n,
            method='procedural mesh construction (art/source/village-houses-b/yp_more.py: lofted ears with kernel rows, husk ribbons, hemp knot and loop); one 1024 atlas, one material',
            based_on='new piece (work pack 2026-11-28 YP08)', note=note_corn(v))
    for v, V in GARLIC.items():
        ASSETS[f'YP08_GarlicString_{v}'] = dict(common, zh=f'蒜串 {v}', palette=(lambda v=v: palette_garlic(v)), build=(lambda P, v=v: build_garlic(P, v)),
            limit=(.24, .18, V['L'] + .02), box=((-.12, -.09, 0.), (.12, .09, V['L'] + .02)), ref='YP08/YP08-concept2', hang_len=(V['L'] - .075, V['L'] - .02), min_count=V['n'],
            method='procedural mesh construction (art/source/village-houses-b/yp_more.py: lofted lobed bulbs, three-strand plaited stems, root tufts, hemp loop); one 1024 atlas, one material',
            based_on='new piece (work pack 2026-11-28 YP08)', note=note_garlic(v))
    for v, V in HATS.items():
        d = 2 * V['R'] + .03
        ASSETS[f'YP08_BambooHat_{v}'] = dict(common, zh=f'斗笠 {v}', palette=(lambda V=V: palette_weave(V['age'], V.get('oiled'))), build=(lambda P, v=v: build_hat(P, v)),
            limit=(d, .25, d + .1), box=((-d / 2, -.22, 0.), (d / 2, .05, d + .1)), ref='YP08/YP08-concept2', hang_len=(2 * V['R'] + .04, 2 * V['R'] + .1), min_count=1,
            method='procedural mesh construction (art/source/village-houses-b/yp_more.py with bk_weave.py: a woven split-bamboo cone in geometry, crown cap and knob, rim hoops, rattan lashing, hemp strap); one 1024 atlas, one material',
            based_on='new piece (work pack 2026-11-28 YP08); bamboo and hemp shaders from mk_mats', note=note_hat(v))
    for v, V in SIEVES.items():
        d = 2 * V['rt'] + .03
        ASSETS[f'YP08_Sieve_{v}'] = dict(common, zh=f'竹篩 {v}', palette=(lambda V=V: palette_weave(V['age'])), build=(lambda P, v=v: build_sieve(P, v)),
            limit=(d, .12, d + .08), box=((-d / 2, -.11, 0.), (d / 2, .03, d + .08)), ref='YP08/YP08-concept2', hang_len=(2 * V['rt'] + .03, 2 * V['rt'] + .09), min_count=1,
            method='procedural mesh construction (art/source/village-houses-b/yp_more.py, bk_baskets.build_tray, bk_weave.py: crossing strips woven in geometry, rim hoops, rattan lashing, hemp loop); one 1024 atlas, one material',
            based_on='BK01 shallow tray build (bk_baskets.py), stood upright and hung on a loop', note=note_sieve(v))
    for v, V in HERB_BUNDLES.items():
        w = 2 * V['spread'] + .1
        ASSETS[f'YP08_HerbBundle_{v}'] = dict(common, zh=f'倒掛藥草束 {v}（{HB_ZH[V["kind"]][:3]}）', palette=(lambda v=v: palette_herb_bundle(v)), build=(lambda P, v=v: build_herb_bundle(P, v)),
            limit=(w, w * .85, V['L'] + .04), box=((-w / 2, -w * .425, 0.), (w / 2, w * .425, V['L'] + .04)), ref='YP08/YP08-concept2',
            hang_len=(V['L'] - .1, V['L'] + .04), min_count=V['n'],
            reference='art/references/YP08/ and art/references/ST01-stall-goods/ST01-concept3-right-herb-bundles.png (A1_concept_3_landmark, right stall)',
            method='procedural mesh construction (art/source/village-houses-b/yp_more.py: lofted stems packed at the tie and fanned out, lobed leaf ribbons, lofted seed spikes / flower whorls, hemp tie and loop); one 1024 atlas, one material',
            based_on='new piece (whole-package check against concept 3; not on the 11/28 work pack list); stem and leaf shaders from st_goods (ST01 herbs)', note=note_herb_bundle(v))
