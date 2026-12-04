"""Field and rubble stone for the Qingxi houses (承天 A1, work pack 2026-12-01), after cr_mats.stone.

cr_mats.stone read as plastic on the QX houses' footings (user review, 2026-12-05): a weak bump (normal map std ~13/255), one even
tone over each stone, and smooth domes. This version keeps cr_mats' colour build-up and moss, and adds what rough stone has:
  - weathered undulations, a sandy grain and pits under a stronger, deeper bump (a Voronoi facet pattern was tried first and read
    as a tiled crackle);
  - mineral flecks, light and dark, and a different shade for each stone (the part's random value);
  - darker cavities, higher roughness, lower specular.
cr_mats.stone itself is unchanged (other kits use it).
"""
import ti_mats as tm
from cr_mats import _p, _wet, _moss
from mk_mats import dabs


def stone(name, light=(.37, .35, .3), dark=(.18, .17, .145), ochre=(.29, .25, .17), moss=.8, crack=.5, lichen=.5, slot='Main', moss_low_z=.3):
    light = tuple(c * .74 for c in light); dark = tuple(c * .76 for c in dark); ochre = tuple(c * .82 for c in ochre)
    m, g = tm._new(name, slot)
    P, Z, up = _p(g)
    rnd = g.attr('part_rand', 'Fac')
    warp = g.vmath('ADD', P, g.vmath('MULTIPLY', g.noise(P, 14.0, 3, .55, out='Color'), (.05, .05, .05)))
    big = g.noise(P, 4.2, 4, .55); d1 = dabs(g, warp, 22.0); d2 = dabs(g, warp, 70.0); d0 = dabs(g, warp, 11.0)
    t = g.math('ADD', g.math('MULTIPLY', big, .46), g.math('ADD', g.math('ADD', g.math('MULTIPLY', d0, .2), g.math('MULTIPLY', d1, .2)), g.math('MULTIPLY', d2, .14)))
    mid = tuple((a + b) / 2 for a, b in zip(light, dark))
    col = g.ramp(t, [(.26, dark), (.46, mid), (.7, light)])
    col = g.mix(g.math('MULTIPLY', g.maprange(g.noise(P, 11.0, 4, .6), .48, .64), .62), col, ochre)
    # each stone its own shade: some darker and greyer, some warmer (the part's random value)
    col = g.mix(g.math('MULTIPLY', g.maprange(rnd, .55, 1.), .3), col, tuple(c * .62 for c in dark))
    col = g.mix(g.math('MULTIPLY', g.maprange(rnd, .4, 0.), .38), col, tuple(min(1., c * 1.12) for c in ochre))
    # weathered relief: undulations a few cm across and a fine sandy grain (multi-octave noise, no cell pattern)
    und = g.noise(warp, 9.0, 5, .62); grain = g.noise(P, 95.0, 4, .7)
    ridge = g.maprange(und, .56, .72); hollow = g.maprange(und, .44, .3)
    col = g.mix(g.math('MULTIPLY', ridge, .2), col, tuple(c * 1.25 for c in light))
    col = g.mix(g.math('MULTIPLY', hollow, .3), col, tuple(c * .7 for c in dark))
    # mineral flecks, light and dark
    fl = g.maprange(g.noise(P, 340.0, 2, .5), .6, .7)
    col = g.mix(g.math('MULTIPLY', fl, .2), col, tuple(min(1., c * 1.45) for c in light))
    dk = g.maprange(g.noise(g.vmath('ADD', P, (3.1, 1.7, 5.3)), 300.0, 2, .5), .62, .72)
    col = g.mix(g.math('MULTIPLY', dk, .25), col, tuple(c * .5 for c in dark))
    pit = g.maprange(g.noise(P, 190.0, 3, .6), .6, .69)
    col = g.mix(g.math('MULTIPLY', pit, .55), col, tuple(c * .42 for c in dark))
    edges = g.voronoi(g.vmath('ADD', g.vmath('MULTIPLY', P, (1, 1, 1.25)), g.vmath('MULTIPLY', g.noise(P, 9.0, 3, .6, out='Color'), (.08, .08, .08))), 5.0)
    crk = g.math('MULTIPLY', g.maprange(edges, .008, .0), g.maprange(g.noise(P, 6.0, 2, .5), .5, .6))
    col = g.mix(g.math('MULTIPLY', crk, crack), col, tuple(c * .4 for c in dark))
    ao = g.ao(.08)
    col = g.mul(1.0, col, g.ramp(ao, [(0, (.22, .2, .22)), (1, (1, 1, 1))]))
    e = g.edge(.008)
    col = g.mix(g.math('MULTIPLY', e, .38), col, tuple(min(1, c * 1.4) for c in light))
    if lichen:
        li = g.math('MULTIPLY', g.maprange(g.noise(P, 78.0, 3, .6), .58, .66), g.maprange(g.noise(P, 3.5, 2, .5), .42, .6))
        col = g.mix(g.math('MULTIPLY', li, lichen), col, (.2, .2, .1))
        lw = g.math('MULTIPLY', g.maprange(g.noise(g.vmath('ADD', P, (7., 2., 4.)), 60.0, 3, .6), .64, .7), g.maprange(g.noise(P, 2.8, 2, .5), .5, .62))
        col = g.mix(g.math('MULTIPLY', lw, lichen * .7), col, (.5, .48, .4))          # pale crust lichen
    col, below = _wet(g, col, Z, P, None)
    mh = None
    if moss:
        col, mm_, fine = _moss(g, col, P, ao, up, Z, min(1., moss * 1.3), low_z=moss_low_z)
        mh = g.math('MULTIPLY', mm_, g.math('ADD', .6, g.math('MULTIPLY', fine, .8)))
    rough = g.math('ADD', .86, g.math('SUBTRACT', g.math('MULTIPLY', pit, .08), g.math('MULTIPLY', ridge, .1)))
    h = g.math('ADD', g.math('MULTIPLY', und, 1.1), g.math('ADD', g.math('MULTIPLY', grain, .32), g.math('MULTIPLY', big, .3)))
    h = g.math('ADD', h, g.math('ADD', g.math('MULTIPLY', crk, -.9), g.math('ADD', g.math('MULTIPLY', pit, -.45), g.math('MULTIPLY', fl, .12))))
    if mh is not None: h = g.math('ADD', h, g.math('MULTIPLY', mh, .9))
    tm._finish(g, col, rough, 0.0, g.bump(h, .9, .01), spec=.18)
    return m
