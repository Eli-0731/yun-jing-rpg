"""YP08 hanging strings (work pack 2026-11-28 B-150h, batch C; chilli, corn and garlic strings, bamboo hats, sieves: 30 in all).
This file: the sample, a string of dried chillies (YP08_ChiliString_A).

Concept: docs/execution/2026-11-28/images/A1_concept_6_homes_lane.png (left: a long string of dried chillies hung from the eave beside
the gate, beside a bunch of corn) and A1_concept_2_entry.png (strings of herbs and chillies under the stall awnings). The work pack:
the chillies dark red, not bright red.
A hemp loop over a nail; under it a knot of hemp where the stems are bound to a cord; down the cord, whorl after whorl of chillies tied
on by their stems, each chilli curving out and down, wrinkled and shrivelled, dark oxblood to brownish red, some darker at the tip; the
string is widest near the top and narrows down, ending in a few loose chillies on the cord's tail.
Origin: bottom centre of the string (z = 0 at its lowest tip), front -Y. Socket_Hang marks the top of the loop (where it hangs on a nail).
One 1024 atlas, one material. No collision (a hanging decoration; nothing walks into it).
"""
import math, random
from mathutils import Vector, Matrix
import vl_mats
import ti_mats as tm
import mk_mats as mm
from cr_parts import rope
from ti_core import S, mesh, torus, socket
from vh_court import along

VARIANTS = {
    'A': dict(L=.93, whorls=15, seed='YP08A'),
    'B': dict(L=.76, whorls=12, seed='YP08B'),
    'C': dict(L=.6, whorls=10, seed='YP08C', mix=(.4, .4, .2)),
    'D': dict(L=.9, whorls=15, seed='YP08D', mix=(.3, .55, .15)),           # hung longest: darker
    'E': dict(L=.5, whorls=8, seed='YP08E'),
    'F': dict(L=.84, whorls=13, seed='YP08F', mix=(.3, .25, .45)),          # last year's: browner
    'G': dict(L=.7, whorls=11, seed='YP08G', mix=(.55, .25, .2)),
    'H': dict(L=.965, whorls=16, seed='YP08H'),
}
MIX_ZH = {None: '深牛血紅為主', (.4, .4, .2): '深紅、暗紅各半', (.3, .55, .15): '掛得最久，暗紅為主', (.3, .25, .45): '去年的，偏褐', (.55, .25, .2): '深牛血紅為主'}
VAR = VARIANTS['A']


def chili_mat(name, base, rough, seed):
    """Dried chilli skin: glossy dark red, crumpled into small creases as it shrank (a net of fine folds, darker and duller in the folds),
    with a coarser blotchy variation from deep oxblood to a browner red; the folds go into the baked normal map."""
    m, g = tm._new(name, 'Main', False)
    P = g.geo('Position')
    off = {'YP08a': 0., 'YP08b': 3.7, 'YP08c': 7.1}[seed]
    Q = g.vmath('ADD', P, (off, off * .5, off * .3))
    n = g.noise(Q, 45., 4, .55)
    W = g.vmath('ADD', Q, g.vmath('MULTIPLY', g.vmath('SUBTRACT', g.noise(Q, 30., 2, .5, out='Color'), (.5, .5, .5)), (.008, .008, .008)))   # warp the cells
    big = g.maprange(g.voronoi(g.vmath('MULTIPLY', W, (1., 1., .28)), 60.), 0., .08, 1., 0.)    # coarse folds, a little stretched along the hang
    fine = g.maprange(g.voronoi(g.vmath('MULTIPLY', W, (1., 1., .5)), 150.), 0., .05, 1., 0.)                                       # fine crinkle
    crease = g.math('MAXIMUM', big, g.math('MULTIPLY', fine, .3))
    col = g.ramp(n, [(.25, tuple(c * .62 for c in base)), (.5, base), (.8, tuple(min(1, c * 1.3) for c in base))])
    col = g.mix(g.math('MULTIPLY', crease, .5), col, tuple(c * .45 for c in base))
    col = g.mul(1.0, col, g.ramp(g.ao(.02), [(0, (.45, .45, .45)), (1, (1, 1, 1))]))
    ro = g.math('ADD', rough, g.math('MULTIPLY', crease, .3))
    h = g.math('SUBTRACT', g.math('MULTIPLY', n, .25), crease)
    tm._finish(g, col, ro, 0.0, g.bump(h, .55, .0015))
    return m


def palette(v='A'):
    P = vl_mats.palette('diligent')
    # dried chillies: deep oxblood, a darker brown-red, and a few duller ones (concept 6; the work pack: dark red, not bright)
    P['chili'] = [chili_mat('Dried_Chili_Oxblood', (.115, .017, .007), .4, 'YP08a'),
                  chili_mat('Dried_Chili_Dark', (.078, .012, .005), .38, 'YP08b'),
                  chili_mat('Dried_Chili_Brown', (.095, .027, .009), .46, 'YP08c')]
    P['calyx'] = tm.plain('Dried_Chili_Calyx', (.07, .058, .026), rough=.75, noise=.5, scale=120., bump=.3)
    P['twine'] = mm.hemp('String_Hemp', (.15, .11, .06), twist=220.0)
    return P


# ------------------------------------------------------------------ one chilli
NR, NL = 9, 8        # ring vertices, rings along the body


def chili(name, base, d, L, rmax, bend, mat, R):
    """A dried chilli from its shoulder at `base`, pointing along unit `d`, length L, curling towards unit `bend`; wrinkled lengthwise.
    Returns the frame at the shoulder (for the calyx)."""
    d = Vector(d).normalized(); bend = Vector(bend); bend = (bend - d * bend.dot(d)).normalized()
    side = d.cross(bend).normalized()
    ph = R.uniform(0, math.tau); tw = R.uniform(-1.5, 1.5); flat = R.uniform(.62, .88); curl = R.uniform(.22, .55)
    kink = [R.uniform(-.06, .06) for _ in range(4)]
    V, F = [], []
    pts = []
    for j in range(NL + 1):
        t = j / NL
        c = base + d * (L * t) + bend * (L * curl * t * t) + side * (L * (kink[0] * math.sin(math.pi * t) + kink[1] * math.sin(2 * math.pi * t)))
        pts.append(c)
    for j in range(NL + 1):
        t = j / NL
        a = pts[min(j + 1, NL)] - pts[max(j - 1, 0)]; a.normalize()
        b = (bend - a * bend.dot(a)).normalized(); s = a.cross(b)
        r = rmax * min(1., .72 + 1.3 * t) * (1 - t) ** .72 + .0015 * (1 - t)
        for i in range(NR):
            th = math.tau * i / NR
            cr = abs(math.sin(1.5 * th + ph + tw * t * 3)); grow = min(1., t * 4)        # creases: narrow valleys between broad ridges
            wr = 1 - .3 * (1 - cr) ** 3 * grow + .08 * math.sin(4 * th + 2 * ph + tw * t * 5) * min(1., t * 3)
            V.append(tuple(pts[j] + (b * math.cos(th) * flat + s * math.sin(th)) * r * wr))
    tip = pts[-1] + (pts[-1] - pts[-2]).normalized() * rmax * .35
    V.append(tuple(tip)); V.append(tuple(pts[0] - d * rmax * .2))
    it, ib = len(V) - 2, len(V) - 1
    for j in range(NL):
        for i in range(NR):
            a, b = j * NR + i, j * NR + (i + 1) % NR
            F.append((a, b, b + NR, a + NR))
    for i in range(NR):
        F.append((NL * NR + i, NL * NR + (i + 1) % NR, it))
        F.append(((i + 1) % NR, i, ib))
    mesh(name, V, F, mat, smooth=True, grain='z', uvw=1.)
    return d, bend, side


def calyx(name, base, d, rs, stem_to, P):
    """The dried calyx cupping the shoulder (five lobes over the body) and the stem from it to the cord."""
    d = Vector(d); up = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))
    b = d.cross(up).normalized(); s = d.cross(b).normalized()
    n = 8; V, F = [], []
    rings = ((-.006, .0045, 0.), (.0, rs * 1.08, .22), (.007, rs * 1.0, .35))
    for k, (o, r, lobe) in enumerate(rings):
        for i in range(n):
            th = math.tau * i / n
            rr = r * (1 + lobe * math.cos(5 * th)) if k else r
            V.append(tuple(base + d * (o + (.004 * math.cos(5 * th) if k == 2 else 0.)) + (b * math.cos(th) + s * math.sin(th)) * rr))
    for k in range(2):
        for i in range(n):
            a, c = k * n + i, k * n + (i + 1) % n
            F.append((a, c, c + n, a + n))
    V.append(tuple(base - d * .006)); ci = len(V) - 1
    for i in range(n): F.append(((i + 1) % n, i, ci))
    mesh(name, V, F, P['calyx'], smooth=True, grain='z', detail=1, uvw=.4)
    # the stem: a thin bent stalk back to the cord
    p0 = base - d * .005
    along(name + '_Stem', tuple(p0), tuple(stem_to), .0022, P['calyx'], verts=5, bevel=0., detail=1, grain='z', uvw=.4)


# ------------------------------------------------------------------ the string
def build_yp08(P, v='A'):
    global VAR
    VAR = VARIANTS[v]
    R = random.Random(VAR['seed'])
    Ltot = VAR['L']
    z_top = Ltot                         # top of the loop
    z_knot = Ltot - .12                  # the binding under the loop
    z0, z1 = .2 * Ltot / .93, z_knot - .02            # whorls of chillies between these heights; below z0 the tail with a few loose ones
    # the cord, wobbling slightly, from the knot down to the tail; the loop above the knot
    cord = [(R.uniform(-.004, .004), R.uniform(-.004, .004), z_knot - (z_knot - .07) * k / 10) for k in range(11)]
    rope('String_Cord', cord, .004, P['twine'], ply=3, uvw=.6)
    rope('String_Loop', [(.022 * math.sin(a), .004 * math.cos(a * 3), z_knot + .015 + (z_top - z_knot - .023) * (1 - math.cos(a)) / 2) for a in
                         [math.pi * k / 14 for k in range(29)]], .0042, P['twine'], ply=3, uvw=.6)
    for k in range(5):                    # the binding: turns of hemp round the gathered stems
        torus('String_Knot', (0., 0., z_knot - .012 + k * .0085), .016, .0042, P['twine'], major=12, minor=4, uvw=.5)
    cx = lambda z: Vector((cord[min(10, max(0, int(round((z_knot - z) / ((z_knot - .07) / 10)))))][0], cord[min(10, max(0, int(round((z_knot - z) / ((z_knot - .07) / 10)))))][1], z))
    n_ch = 0
    nw = VAR['whorls']
    for w in range(nw):
        z = z1 - (z1 - z0) * w / (nw - 1) + R.uniform(-.008, .008)
        f = (z - z0) / (z1 - z0)                                       # 1 at the top, 0 at the bottom of the whorls
        k = 7 if f > .4 else 6
        a0 = R.uniform(0, math.tau)
        out_r = .022 + .006 * f
        for i in range(k):
            a = a0 + math.tau * i / k + R.uniform(-.25, .25)
            radial = Vector((math.cos(a), math.sin(a) * .58, 0.))          # flatter front to back (it hangs against a wall or post)
            droop = R.uniform(.55, .95)
            d = (radial * (.5 + .35 * f) * R.uniform(.75, 1.25) + Vector((0, 0, -droop))).normalized()
            L = R.uniform(.13, .18) * (.85 + .2 * f)
            rmax = R.uniform(.019, .025)
            c = cx(z)
            base = c + radial * out_r + Vector((0, 0, -.004))
            bend = R.choice((radial, radial * -1, Vector((-radial.y, radial.x, 0.)), Vector((radial.y, -radial.x, 0.))))
            m = P['chili'][R.choices((0, 1, 2), VAR.get('mix', (.5, .3, .2)))[0]]
            chili(f'Chili_{n_ch}', base, d, L, rmax, bend, m, R)
            calyx(f'Chili_{n_ch}_Calyx', base, d, rmax * .78, tuple(c + radial * .004 + Vector((0, 0, .006))), P)
            n_ch += 1
    # the tail: three loose chillies tied at the cord's end, hanging nearly straight down
    for i in range(3):
        a = R.uniform(0, math.tau) + i * 2.1
        radial = Vector((math.cos(a), math.sin(a) * .8, 0.))
        z = .085 + .03 * i
        c = cx(z)
        d = (radial * .15 + Vector((0, 0, -1))).normalized()
        base = c + radial * .012 + Vector((0, 0, -.004))
        chili(f'Chili_{n_ch}', base, d, R.uniform(.12, .14), R.uniform(.016, .019), radial, P['chili'][i % 2], R)
        calyx(f'Chili_{n_ch}_Calyx', base, d, .013, tuple(c + Vector((0, 0, .006))), P)
        n_ch += 1
    S['chilies'] = n_ch
    # put the lowest tip on z = 0 (the kit's origin rule: bottom centre)
    import bpy
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); zmin = 1e9
    for o in S['parts']:                  # measured with modifiers applied (the evaluated mesh), so the export lands on z = 0
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        zmin = min([zmin] + [(e.matrix_world @ vv.co).z for vv in me.vertices]); e.to_mesh_clear()
    for o in S['parts']: o.location.z -= zmin
    S['hang_top'] = z_top - zmin
    socket('Socket_Hang', (0., 0., z_top - zmin))
    S['prop'] = dict(kind='hang')


NOTE = ('辣椒串（概念圖 6 左邊院門旁屋簷下那串、概念圖 2 攤位垂簾下的掛串）：麻繩圈掛在釘子上，底下一團麻繩把辣椒梗綁在一條麻繩上；'
        '順著繩子一層一層綁上乾辣椒，每根往外往下彎、皺縮，顏色是暗紅（深牛血紅、偏褐的暗紅，少數比較暗沉），不是鮮紅；上面最寬、往下收，'
        '尾端繩子上掛三根散的。每根辣椒有乾掉的五瓣萼片和一小段梗。原點在最下面辣椒尖端的正下方（z = 0），Socket_Hang 是繩圈頂端（掛在釘子上的位置）。沒有碰撞。')


def register(ASSETS):
    for v, V in VARIANTS.items():
        note = NOTE if v == 'A' else NOTE.replace('辣椒串（', f'辣椒串 {v}（長約 {V["L"]:.2f} m、{V["whorls"]} 層、{MIX_ZH[V.get("mix")]}；', 1)
        ASSETS[f'YP08_ChiliString_{v}'] = dict(
            zh=f'辣椒串 {v}', kind='hang', cond='diligent', palette=(lambda v=v: palette(v)), build=(lambda P, v=v: build_yp08(P, v)),
            limit=(.44, .34, 1.0), tex=1024, ver='v001', box=((-.22, -.17, 0.), (.22, .17, 1.0)), ref='YP08/YP08-concept6', slot='A1_QingxiVillage_HangingString',
            minTier='standard', clamp_max=.03, uv_shape='CONVEX', atlases={'Main': ['Main', 'Detail_Small']}, hidden_uvw_scale=.25, no_collision=True, rebase_lowest=True,
            hang_len=(.85, 1.0) if v == 'A' else (V['L'] - .02, V['L'] + .08), min_count=70 if v == 'A' else V['whorls'] * 5,
            origin='bottom centre of the string (z = 0 at its lowest tip), front -Y; Socket_Hang at the top of the loop',
            method='procedural mesh construction (art/source/village-houses-b/yp_strings.py: lofted wrinkled chillies with calyx and stem, hemp cord, '
                   'loop and binding); procedural shaders baked to one 1024 atlas (Main), one material',
            reference='art/references/YP08/ (crops of A1_concept_6_homes_lane left and A1_concept_2_entry stall strings)',
            based_on='new piece (work pack 2026-11-28 YP08); hemp shader from mk_mats.hemp' + ('' if v == 'A' else '; same build as YP08_ChiliString_A with its own length, layers, colour mix and seed'),
            note=note)


# ------------------------------------------------------------------ measured checks
def hang_checks(aid, check, cfg):
    import numpy as np
    from ti_core import S as S_
    objs = [o for g, o in S_['lods'][0].items()]
    zs = []
    for o in objs:
        M = o.matrix_world
        zs += [(M @ vv.co).z for vv in o.data.vertices]
    top, bot = max(zs), min(zs)
    a, b = cfg['hang_len']
    check('hanging_length', a <= top - bot <= b, {'length_m': round(top - bot, 3), 'expected_m': [round(a, 3), round(b, 3)]})
    res = {'length_m': round(top - bot, 3)}
    for key, zh in (('chilies', 'chilies_count'), ('items', 'items_count')):
        if key in S_:
            check(zh, S_[key] >= cfg.get('min_count', 1), {key: S_[key], 'minimum': cfg.get('min_count', 1)}); res[key] = S_[key]
    return res
