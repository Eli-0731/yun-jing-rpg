"""QB01a water mill house (work pack 2026-12-04 B, batch 1), the full model after the greybox (qb01_greybox.py, g7).

Lot (-61, 70), 6 x 8 m walls, one storey, rot_z -70 deg. Local frame as every house here: origin at the floor centre, z = 0 ground,
front (the placement plan's red edge) towards -Y. The front is the 6 m gable: double door on the right, a plank mill-room wall on the
left where the wheel's axle goes in (the wheel itself is QB01b, its socket is left here). World north is local -X: that long wall faces
K4 and carries the lit lattice window and the paper lantern.

Roof: a double eave (重簷). The upper roof is the qx tile roof (qx_roof.py on vh_roof.py), ridge along local Y, gables at the front
and back over a plastered gable with a timber frame. Under it a pent skirt (披簷) runs round all four walls; its corners are hipped:
each side's tiles stop at the hip line course by course, and a hip of ridge tiles covers the joint. Seen from K4 this reads as the
work pack's hip-gable over a skirt; the gable ends are plain gables over the skirt, as the chosen three-view (cand-2) draws them.

Walls: the material kit's way (docs/standards/material-kit, section 4): a rubble core, a 2.5 cm lime plaster shell over it, and where
the plaster has fallen off the shell is really missing, its broken edge shows its thickness and the rubble behind it. More peeled low
than high. A dry-laid rubble foot 0.9 m high, proud of the plaster. Plaster colour after ct_mats.plaster_mat (scanned broken plaster,
desaturated to cream, rain streaks, ochre stains, small spalls, splash at the foot), on the baking node tree of ti_mats.

Parts and materials otherwise as the A1 village houses (village-houses-b: qx_house.py, qx_h04.py, qx_h05.py, qx_h24.py).
"""
import math, random, sys, os
from pathlib import Path
from mathutils import Vector, noise
from ti_core import S, box, cyl, mesh, socket, xf, T, RZ
from cr_parts import rbox
import fr_parts as FP
import ti_mats as tm
import vl_roof as RF
import vh_roof as VR
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import qx_h04 as H4
import qx_h05 as H5
from vh_court import along, slab

KIT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(KIT_DIR, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'docs', 'standards', 'material-kit'))
import ct_mats as CT

# ---- dimensions (m), from the greybox g7
W, D = 6., 8.
X0, X1, YF, YB = -W / 2, W / 2, -D / 2, D / 2
WT, PL, FOOT = .4, .3, .5                    # v002: foot .9 -> .5 m (the concept's plaster runs nearly to the ground)
SK_TOP, SK_EAVE, SK_OUT = 3.62, 3.15, .95            # skirt: at the wall, at the eave, reach
SK_SL = math.atan2(SK_TOP - SK_EAVE, SK_OUT); SK_LEN = math.hypot(SK_TOP - SK_EAVE, SK_OUT)
ROOF = dict(z0=3.82, rise=2.78, depth_front=3.95, depth_back=3.95, xh=4.3, lift_eave=.06, lift_end=.02)
WTOP = 4.0                                           # long walls' top (wall plate), under the upper roof
DOOR_X, DOOR_W, DOOR_H = 1.5, 1.4, 2.4
BAY_X1 = .45                                         # the plank mill-room wall runs X0 .. BAY_X1 on the front
WHEEL_X, WHEEL_OUT, AXLE_Z = X0 + 1.45, 1.35, 1.75   # QB01b: wheel centre along the front, out from the wall, axle height
WIN_N = 1.7 
LIT = .6                                            # emission strength of the lit window paper and lantern (v001 2.5/3 burnt to white; amber now)
                                         # north wall's lit window, local x of that wall (world y = -1.7: near the wheel end)
LANTERN_N = -.35


def under(x, y):
    """Underside of the upper roof's boards above house (x, y): the roof frame's x runs along house y, its y along -house x."""
    return VR.z(y, min(1., abs(x) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


# ------------------------------------------------------------------ materials
def plaster_shell_mat(name='QB_Lime_Plaster', tint=(.9, .8, .62)):
    """ct_mats.plaster_mat rebuilt on the ti_mats baking tree (OUT_COLOR / OUT_ROUGH ...), so the atlas bake reads it."""
    m, g = tm._new(name, 'Main')
    N, L = m.node_tree.nodes, m.node_tree.links
    # v002: every coordinate is the wall's own (x along the wall, y out of it, z up), stored on each shell as the point attribute
    # qb_wco. Object coordinates changed when the pipeline joined the four shells into one object before the bake: the box projection
    # then sampled the scan side-on and v001's baked plaster came out streaked and blue-grey. With qb_wco the bake matches the preview.
    W = N.new('ShaderNodeAttribute'); W.attribute_type = 'GEOMETRY'; W.attribute_name = 'qb_wco'; W = W.outputs['Vector']
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(W, sp.inputs[0])
    fl = N.new('ShaderNodeCombineXYZ'); L.new(sp.outputs['X'], fl.inputs['X']); L.new(sp.outputs['Z'], fl.inputs['Y'])
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 2.2,) * 3; L.new(fl.outputs[0], mp.inputs['Vector'])
    sc_ = []
    for suf, cs in (('diff', 'sRGB'), ('rough', 'Non-Color'), ('nor_gl', 'Non-Color')):   # the scan, flat on the wall's face (was BOX)
        t = CT.tex_img(N, f'rough_plaster_broken_{suf}_1k.jpg', cs); L.new(mp.outputs[0], t.inputs['Vector']); sc_.append(t.outputs['Color'])
    nm = N.new('ShaderNodeNormalMap'); L.new(sc_[2], nm.inputs['Color'])
    pc, pr, pn = sc_[0], sc_[1], nm.outputs['Normal']
    nzw = lambda scale, detail, rough, stretch=None: CT.nz(N, L, scale, detail, rough, stretch, W)
    big = CT.mask(N, L, nzw(.35, 4, .5), .42, .6)
    if WALL_V >= 4: tint = (.84, .82, .76)                # v005: the concept's lime is grey-white, not warm cream
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .38 if WALL_V >= 4 else .62; hs.inputs['Value'].default_value = 1.25 if WALL_V >= 4 else 1.3
    L.new(pc, hs.inputs['Color'])
    c = CT.mix(N, L, .5, CT.mix(N, L, big, hs.outputs[0], tint), hs.outputs[0], 'OVERLAY')
    c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(3, 4, .5, (7, 7, .22)), [(.6, (1, 1, 1)), (.82, (.86, .8, .7))]), 'MULTIPLY')
    c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(14, 6, .7), [(.6, (1, 1, 1)), (.7, (.78, .71, .6))]), 'MULTIPLY')
    c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(2.2, 8, .7), [(.5, (1, 1, 1)), (.8, (.88, .81, .69))]), 'MULTIPLY')
    if WALL_V >= 3:                                       # v003: pitted, speckled lime (dark pits, grey flecks, a mottled tone)
        # v004: strong enough to read from K4 (8-10 m): the concept's lime is mottled all over, not only pitted up close
        c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', CT.mask(N, L, nzw(3.5, 6, .65), .55, .72), .6), c, (.88, .83, .73))                       # chalky pale patches
        c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(.9, 5, .6), [(.3, (.78, .72, .62)), (.6, (1, 1, 1))]), 'MULTIPLY')    # broad tone
        c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(12, 5, .65), [(.58, (1, 1, 1)), (.7, (.6, .53, .43))]), 'MULTIPLY')   # hand-sized grime
        c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(5, 6, .6, (5, 5, .12)), [(.55, (1, 1, 1)), (.72, (.68, .64, .55))]), 'MULTIPLY')  # run-down streaks
        c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(45, 3, .6), [(.6, (1, 1, 1)), (.67, (.42, .37, .3))]), 'MULTIPLY')    # dark flecks
        c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(150, 2, .5), [(.64, (1, 1, 1)), (.72, (.55, .5, .44))]), 'MULTIPLY')  # pits
    if WALL_V >= 4:                                       # v005: coarser, greyer mottling (the concept's trowelled lime): big grey clouds,
        # palm-to-arm sized grey-brown blotches, grey-green damp low down, and a stronger coarse relief in the normal
        c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(1.6, 6, .6), [(.38, (.7, .69, .66)), (.62, (1, 1, 1))]), 'MULTIPLY')        # grey clouds
        c = CT.mix(N, L, 1, c, CT.ramp(N, L, nzw(6, 5, .62), [(.56, (1, 1, 1)), (.68, (.66, .62, .55))]), 'MULTIPLY')        # coarse blotches
        c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', CT.mask(N, L, nzw(2.5, 5, .6), .5, .66), .45), c, (.93, .92, .88))         # whitewash remnants
        dmp = CT.mth(N, L, 'MULTIPLY', CT.mth(N, L, 'SUBTRACT', 1, CT.mask(N, L, sp.outputs['Z'], FOOT + .3, FOOT + 2.)), CT.mask(N, L, nzw(1.2, 4, .6), .35, .6))
        c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', dmp, .55), c, (.5, .52, .46))                                              # grey-green damp
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .01
        L.new(nzw(9, 6, .65), bp.inputs['Height']); L.new(pn, bp.inputs['Normal']); pn = bp.outputs['Normal']
    low = CT.mth(N, L, 'MULTIPLY', CT.mth(N, L, 'SUBTRACT', 1, CT.mask(N, L, sp.outputs['Z'], FOOT + .05, FOOT + (1.1 if WALL_V >= 3 else .7))), .45)
    c = CT.mix(N, L, low, c, (.27, .26, .16))          # v002: grime with a little moss green at the foot, as in the concept
    tm._finish(g, c, pr, 0., normal=pn)
    return m


def lit_paper_mat(name, base, bright, fibre=(.8, .3, .07), glow=1.):
    """v002: paper lit from inside, as the concept paints it: saturated amber with soft fibre clouds. The shared cr_mats.paper carries a
    white sheen and a bright specular for paper in daylight, and under that the glow washed out to peach. The glow is the colour itself."""
    m, g = tm._new(name, 'Main')
    N, L = m.node_tree.nodes, m.node_tree.links
    c = CT.mix(N, L, CT.mask(N, L, CT.nz(N, L, 9, 4, .55), .4, .65), base, bright)
    c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', CT.mask(N, L, CT.nz(N, L, 60, 3, .6), .55, .7), .35), c, fibre)
    # the diffuse colour is dark (a third): lit paper reads by its own glow; a bright orange albedo in direct sun washed out to cream
    tm._finish(g, CT.mix(N, L, 1., c, (.3, .3, .3), 'MULTIPLY'), .88, 0., emit=CT.mix(N, L, 1., c, (glow,) * 3, 'MULTIPLY'), sheen=0., spec=.12)
    # glow: the emission map carries each paper's own share (one strength for the whole baked Main material)
    return m


# the mill's own tile set (v002): the concept's roof is grey with moss in every channel and yellow lichen, not the village's
# black-brown QX3. Same qx3 tile shader and cell layout, its own tones and more moss; baked once to QB_Shared/Textures/QB01_RoofTiles_*.
QB_TILE_DIR = Path(__file__).resolve().parents[3] / 'art' / 'exports' / 'qingxi-mill-vines-b' / 'QB_Shared' / 'Textures'
QB_TONES = ((.03, .03, .028), (.042, .041, .037), (.055, .053, .047), (.068, .064, .055), (.06, .05, .038))
QB_LICHEN = ((.2, .18, .1), (.32, .27, .12))
QB_MOSS = ((.03, .045, .012), (.07, .09, .022), (.13, .15, .04))


def mill_tiles():
    QR.PREFIX = 'QB01_RoofTiles'; QR.STYLE = 'qx3'; QR.QX_DIR = QB_TILE_DIR
    QR.QX3_TONES, QR.QX3_LICHEN, QR.QX3_MOSS = QB_TONES, QB_LICHEN, QB_MOSS
    amts = ((.75, .3), (.55, .2), (1.5, .22), (.65, .5))
    QR.qx3_cells = lambda: [QR.qx3_tile(f'QB01_Cell_{kind}_{n}', kind, moss=a, lichen=l) for kind in ('pan', 'roll') for n, (a, l) in zip(('Old', 'Dark', 'Moss', 'Lichen'), amts)]


def palette():
    QR.qx3 = mill_tiles                     # H4.palette calls QR.qx3(): the mill's set instead (this run builds only the mill)
    P = H5.palette()
    P['shell'] = plaster_shell_mat()
    # the rubble core behind fallen plaster: dark earth-and-lime mortar in the joints, not the pale bedding of the foot
    P['core'] = Q.cm.stone('QB_Core_Mortar', light=(.36, .3, .22), dark=(.2, .16, .11), ochre=(.3, .23, .14), moss=.5, crack=.3, lichen=.2)
    if WALL_V >= 3:                                       # v003: the stones the losses show, grey-brown and lime-stained (the concept's)
        P['core_stone'] = [Q.cm.stone('QB_Core_Stone_0', light=(.33, .31, .27), dark=(.16, .15, .13), ochre=(.3, .25, .17), moss=.35, crack=.4, lichen=.15),
                           Q.cm.stone('QB_Core_Stone_1', light=(.28, .27, .24), dark=(.13, .12, .11), ochre=(.26, .22, .15), moss=.5, crack=.4, lichen=.2)]
    P['paper_lit'] = lit_paper_mat('QB_Window_Paper_Lit', (1., .3, .04), (1., .4, .08), glow=.5)
    P['lantern_paper'] = lit_paper_mat('QB_Lantern_Paper', (1., .48, .1), (1., .58, .16), glow=.55)   # in the skirt's shade it glows by itself: yellower (redder reads pink)
    for k in ('paper_lit', 'lantern_paper'): tm.set_emission(P[k], LIT)               # the bake reads OUT_EMIT (= the paper colour): the glow follows it
    return P


# ------------------------------------------------------------------ the plaster shell, really peeled
def _nv(x, z, seed, peel, z0):
    p = Vector((x, 0., z)) + Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    zr = z - z0
    return (.5 + .5 * noise.noise(p * 1.35) + .28 * noise.noise(p * 5.5) + .14 * noise.noise(p * 11) + .05 * noise.noise(p * 23)
            + .06 - .14 * min(1., zr / 1.5) + peel)


WALL_V = 4                                           # 4 = v005 grey coarse lime; v003/v004 plaster losses (below); 2 = v002's noise blobs (_nv)


def _loss(x, z, seed, peel, x0, x1, zb, zt):
    """v003, as the concept paints it: the plaster has gone in a ragged band over the foot (its top a coastline of small bays and
    notches, high in some stretches, nearly nothing in others), at the wall's ends, a little under the eave, and in a few hand-sized
    spalls. v002's blobs of 0.5-1 m in the middle of the wall read as stickers. True where the rubble shows."""
    n = lambda a, b, f: noise.noise(Vector((a * f + seed * 13.1, seed * 7.7, b * f + seed * 3.3)))
    zr = z - zb(x)
    amp = max(0., .25 + 1.05 * n(x, 0., .7) + .25 * n(x, 0., 2.1) + peel * 4.)                   # where along the wall the band is high
    top = amp * (.35 + .5 * (.5 + .5 * n(x, 0., 1.3))) + .1 * n(x, z, 4.5) + .05 * n(x, z, 11.) + .025 * n(x, z, 27.)
    if zr < top: return True
    de = min(x - x0, x1 - x)                                             # the wall's ends: a strip that comes and goes up the corner
    if de < .03 + .16 * max(0., n(0., z, 1.7) + .2) + .05 * n(x, z, 9.) + .02 * n(x, z, 25.): return True
    if zt(x) - z < .02 + .1 * max(0., n(x, 0., 1.1)) + .03 * n(x, z, 12.): return True
    sp = n(x, z, 6.) + .35 * n(x, z, 15.) + .15 * n(x, z, 33.)            # small spalls, more of them low
    return sp > .66 + .22 * min(1., zr / 2.5)


def shell(P, name, x0, x1, zb, zt, holes, seed, peel, cell=None):
    """In a wall frame (face y = 0, out -y): a plaster skin over x0..x1, from zb(x) to zt(x), minus holes [(a, b, c, d)], minus where
    the noise says it has fallen. Returns missing(x, z): True where the rubble shows."""
    thr = .62
    cell = cell or (.03 if WALL_V >= 3 else .045)
    nx, z_lo, z_hi = int(round((x1 - x0) / cell)), min(zb(x0), zb(x1), zb((x0 + x1) / 2)) - cell, max(zt(x0), zt(x1), zt((x0 + x1) / 2), zt(0.)) + cell
    nz = int(math.ceil((z_hi - z_lo) / cell)); cw = (x1 - x0) / nx
    def region(i, k):
        u, z = x0 + (i + .5) * cw, z_lo + (k + .5) * cell
        return zb(u) <= z <= zt(u) and not any(a < u < b and c < z < d for a, b, c, d in holes)
    def kept(i, k):
        u, z = x0 + (i + .5) * cw, z_lo + (k + .5) * cell
        if WALL_V >= 3: return region(i, k) and not _loss(u, z, seed, peel, x0, x1, zb, zt)
        return region(i, k) and _nv(u, z, seed, peel, FOOT) < thr
    K = {(i, k) for i in range(nx) for k in range(nz) if kept(i, k)}
    # clean the noise: no lone flakes, no pinholes (a cell with 1 or fewer kept neighbours goes, a missing one with 3 or more comes back)
    n4 = lambda i, k: sum(q in K for q in ((i - 1, k), (i + 1, k), (i, k - 1), (i, k + 1)))
    for _ in range(3):
        drop = {c for c in K if n4(*c) <= 1}
        add = {(i, k) for i in range(nx) for k in range(nz) if (i, k) not in K and region(i, k) and n4(i, k) >= 3}
        K = (K - drop) | add
    idx, V = {}, []
    def vid(i, k):
        if (i, k) not in idx:
            x = x0 + i * cw; z = z_lo + k * cell
            z = min(max(z, zb(x)), zt(x))                   # the top and bottom rows sit on the outline (the roof's slope, the foot)
            idx[(i, k)] = len(V); V.append([x, 0., z])
        return idx[(i, k)]
    F = [(vid(i, k), vid(i + 1, k), vid(i + 1, k + 1), vid(i, k + 1)) for i, k in K]
    # broken edges: walk the boundary where the plaster fell (a cell edge between a kept cell and a fallen one inside the region) and
    # smooth it along itself, five passes: the staircase of the grid becomes a ragged curve (ct_mats.plaster_shell's way)
    nb = {}
    for i, k in K:
        for (a, b), q in ((((i, k), (i + 1, k)), (i, k - 1)), (((i + 1, k), (i + 1, k + 1)), (i + 1, k)), (((i + 1, k + 1), (i, k + 1)), (i, k + 1)), (((i, k + 1), (i, k)), (i - 1, k))):
            if q in K: continue
            ok = 0 <= q[0] < nx and 0 <= q[1] < nz and region(*q)
            va, vb = idx[a], idx[b]
            nb.setdefault(va, []).append((vb, ok)); nb.setdefault(vb, []).append((va, ok))
    free = {v for v, L in nb.items() if len(L) == 2 and all(ok for _, ok in L)}
    for _ in range(1 if WALL_V >= 3 else 2):              # v002: 2 passes (4 rounded the smaller holes into cheese holes); v003: 1 on a finer grid
        new = {}
        for v in free:
            (a, _), (b, _) = nb[v]
            new[v] = ((V[v][0] * 2 + V[a][0] + V[b][0]) / 4, (V[v][2] * 2 + V[a][2] + V[b][2]) / 4)
        for v, (x, z) in new.items(): V[v][0], V[v][2] = x, z
    for v in free:                                        # and break the smooth curve a little: chipped, not drawn
        x, z = V[v][0], V[v][2]
        V[v][0] += .026 * noise.noise(Vector((x * 14, seed, z * 14))) + .014 * noise.noise(Vector((x * 40, seed, z * 40)))
        V[v][2] += .026 * noise.noise(Vector((z * 14, seed + 3, x * 14))) + .014 * noise.noise(Vector((z * 40, seed + 3, x * 40)))
        if WALL_V >= 3:                                   # v003: a finer crumble on the rim
            V[v][0] += .007 * noise.noise(Vector((x * 110, seed + 5, z * 110))); V[v][2] += .007 * noise.noise(Vector((z * 110, seed + 7, x * 110)))
    for v in V:                                           # the skin bellies a little and its broken rim curls out
        v[1] = -.0175 - .008 * (noise.noise(Vector((v[0] * 1.5, seed, v[2] * 1.5))) + 1) * .5 - .002 * noise.noise(Vector((v[0] * 18, seed, v[2] * 18)))
    if F:
        # v003: a 1.2 cm skin (the concept's lime coat is thin; v002's 2.5 cm rim cast a black outline round every loss)
        o = mesh(name, [tuple(v) for v in V], F, P['shell'], solid=.012 if WALL_V >= 3 else .025, group='Main', grain='x', uvw=1.)
        import bmesh                                      # the flat inside of the skin needs no grid: merge it, keep the broken rims
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(5.), verts=bm.verts[:], edges=bm.edges[:])
        bm.to_mesh(o.data); bm.free(); o.data.update()
        me = o.data; wco = me.attributes.new('qb_wco', 'FLOAT_VECTOR', 'POINT')   # the wall frame's coordinates, for the plaster shader
        wco.data.foreach_set('vector', [c for v in me.vertices for c in v.co])
    if WALL_V >= 3:                                       # the rubble goes a little under the rim
        return lambda x, z: zb(x) <= z <= zt(x) and any(_loss(x + dx, z + dz, seed, peel, x0, x1, zb, zt) for dx, dz in ((0, 0), (.06, 0), (-.06, 0), (0, .06), (0, -.06)))
    return lambda x, z: zb(x) <= z <= zt(x) and _nv(x, z, seed, peel, FOOT) >= thr - .07


def rubble_behind(P, R, name, x0, x1, z0, z1, missing, holes):
    """The rubble the fallen plaster shows: stones only where it shows, their crowns just inside the plaster's face."""
    keep = lambda x, z: missing(x, z) and not any(a - .05 < x < b + .05 and c - .05 < z < d + .05 for a, b, c, d in holes)
    if WALL_V >= 3:                                       # v003: small flat grey stones sunk in the dark core mortar, not pale pillows
        QB.panel(name, R, x0, x1, z0, z1, P['core_stone'], lambda z: -.006, keep=keep, size=(.2, .11), joint=.022, bulge=(.008, .018), back=.04)
        return
    QB.panel(name, R, x0, x1, z0, z1, P['wall_stone'], lambda z: -.03, keep=keep, size=(.34, .19), bulge=(.03, .048), back=.05)


def foot(P, R, name, x0, x1, door=None):
    """The dry-laid rubble foot from the ground to about FOOT, proud of the plaster, ragged at its top."""
    ph = R.uniform(0, 6.28)
    spans = [(x0, x1, FOOT + .18)]
    if door: spans = [(x0, door[0] - .12, FOOT + .18), (door[0] - .12, door[1] + .12, PL), (door[1] + .12, x1, FOOT + .18)]
    for i, (a, b, t) in enumerate(spans):
        low = t <= PL
        keep = (lambda x, z: True) if low else (lambda x, z: z < FOOT - .12 or z < FOOT + .05 * math.sin(x * 2.3 + ph))
        QB.bed(f'{name}_Bed_{i}', a, b, 0., PL - .015 if low else FOOT - .1, P['mortar'], Q.foot_proud)
        QB.panel(f'{name}_Stone_{i}', R, a, b, 0., t, P['wall_stone'], Q.foot_proud, size=(.46, .27), keep=keep)


# ------------------------------------------------------------------ walls
def frame(side):
    """Wall frames: face at local y = 0, out -y, local x along the wall."""
    return {'Front': T(0., YF, 0.), 'Back': T(0., YB, 0.) @ RZ(math.pi), 'North': T(X0, 0., 0.) @ RZ(-math.pi / 2),
            'South': T(X1, 0., 0.) @ RZ(math.pi / 2)}[side]


def to_world(side, x):
    """House (x, y) of local x on the face of a wall."""
    return {'Front': (x, YF), 'Back': (-x, YB), 'North': (X0, -x), 'South': (X1, x)}[side]


def long_wall(P, R, side, ops, peel, seed, lit=()):
    L = D
    with xf(frame(side)):
        slab(f'Wall_{side}', L - .02, ops, PL - .02, WTOP - .14, 0., WT, P['core'], P['plaster_in'])
        box(f'Wall_Plate_{side}', (0., .1, WTOP - .07), (L + .14, .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
        holes = [(cx - w / 2 - .08, cx + w / 2 + .08, sill - .1, hd + .1) for cx, w, sill, hd, kind in ops]
        zb = lambda x: FOOT + .02 + .04 * math.sin(x * 2.3 + seed)
        zt = lambda x: WTOP - .14
        miss = shell(P, f'Plaster_{side}', -L / 2, L / 2, zb, zt, holes, seed, peel)
        rubble_behind(P, R, f'Wall_Rubble_{side}', -L / 2 + .05, L / 2 - .05, FOOT - .05, WTOP - .2, miss, holes)
        foot(P, R, f'Foot_{side}', -L / 2 + .05, L / 2 - .05)
        for cx, w, sill, hd, kind in ops:
            Q.lattice_window(dict(P, paper=P['paper_lit']) if cx in lit else P, R, f'Window_{side}_{cx:+.1f}', cx, sill, w, hd - sill)
        n = 11                                                       # K4: a row of short corbels under the upper eave
        for i in range(n):
            x = -L / 2 + .35 + (L - .7) * i / (n - 1)
            box(f'Eave_Corbel_{side}', (x, -.24, WTOP - .2), (.11, .5, .13), P['timber'], bevel=.012, seg=2, group='Wood', grain='y')
            rbox(f'Eave_Corbel_Head_{side}', (x, -.46, WTOP - .29), (.11, .1, .12), P['timber'], r=.03, amp=.003, seed=700 + i, div=.1, group='Wood', grain='z')
            along(f'Eave_Corbel_Brace_{side}', (x, -.02, WTOP - .62), (x, -.32, WTOP - .26), .03, P['timber'], verts=6, group='Wood', grain='z', detail=1)


def gable_wall(P, R, side, ops, peel, seed, lit=()):
    """Back gable: plaster from the foot to the upper roof, a timber beam at the skirt and three posts in the gable."""
    L = W - 2 * WT - .02
    with xf(frame(side)):
        slab(f'Wall_{side}', L, ops, PL - .02, WTOP, 0., WT, P['core'], P['plaster_in'])
        holes = [(cx - w / 2 - .08, cx + w / 2 + .08, sill - .1, hd + .1) for cx, w, sill, hd, kind in ops]
        zb = lambda x: FOOT + .02 + .04 * math.sin(x * 2.3 + seed)
        zt = lambda x: under(-x if side == 'Back' else x, YB if side == 'Back' else YF) - .015
        miss = shell(P, f'Plaster_{side}', -W / 2, W / 2, zb, zt, holes, seed, peel)
        rubble_behind(P, R, f'Wall_Rubble_{side}', -W / 2 + .05, W / 2 - .05, FOOT - .05, zt(0.), miss, holes)
        foot(P, R, f'Foot_{side}', -W / 2 + .05, W / 2 - .05)
        for cx, w, sill, hd, kind in ops:
            Q.lattice_window(dict(P, paper=P['paper_lit']) if cx in lit else P, R, f'Window_{side}_{cx:+.1f}', cx, sill, w, hd - sill)
        gable_frame(P, side)


def gable_frame(P, side):
    """Over the skirt: a tie beam, a king post and two queen posts up to the roof, plastered between (cand-2's gable)."""
    zt = lambda x: under(-x if side == 'Back' else x, YB if side == 'Back' else YF)
    box(f'Gable_Beam_{side}', (0., -.04, SK_TOP + .3), (W + .1, .16, .2), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
    for x in (-1.05, 0., 1.05):
        z0, z1 = SK_TOP + .4, zt(x) - .02
        box(f'Gable_Post_{side}', (x, -.045, (z0 + z1) / 2), (.15, .14, z1 - z0), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
    box(f'Gable_Collar_{side}', (0., -.05, SK_TOP + 1.35), (2.4, .13, .15), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')


def front_wall(P, R):
    """The front gable: a plank mill-room wall left (X0 .. BAY_X1), plaster round the double door right, the gable over the skirt."""
    L = W - 2 * WT - .02
    door = (DOOR_X, DOOR_W, PL, DOOR_H, 'door')
    with xf(frame('Front')):
        slab('Wall_Front', L, [door], PL - .02, WTOP, 0., WT, P['core'], P['plaster_in'])
        # plank wall: corner post, a post at its right end, a mid rail and a sill, vertical boards of uneven width
        for x, w_ in ((X0 + .1, .22), (BAY_X1 - .02, .2)):
            box('Bay_Post', (x, -.05, (FOOT - .05 + SK_TOP) / 2), (w_, .22, SK_TOP - FOOT + .05), P['timber'], bevel=.014, seg=2, group='Wood', grain='z')
        for z, h in ((FOOT + .04, .14), (2.05, .13), (SK_TOP - .16, .16)):
            box('Bay_Rail', ((X0 + BAY_X1) / 2, -.07, z), (BAY_X1 - X0 - .2, .12, h), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
        x = X0 + .21
        while x < BAY_X1 - .12:
            w_ = min(R.uniform(.17, .27), BAY_X1 - .12 - x)
            if w_ < .06: break
            zt = SK_TOP - .08 + R.uniform(-.03, .02)
            rbox('Bay_Board', (x + w_ / 2, -.025, (FOOT + .02 + zt) / 2), (w_ - .012, .035, zt - FOOT - .02), P['plank'], r=.006, amp=.003, freq=5., seed=int(x * 100), div=.2,
                 rot=(0., R.uniform(-.004, .004), 0.), group='Wood', grain='z')
            x += w_
        # the axle's bearing: a timber block bolted through the planks, a stone corbel under it
        box('Axle_Bearing', (WHEEL_X, -.16, AXLE_Z), (.46, .2, .42), P['timber'], bevel=.02, seg=2, group='Wood', grain='x')
        cyl('Axle_Bearing_Ring', (WHEEL_X, -.27, AXLE_Z), .16, .03, P['iron'], axis='y', verts=20, bevel=.004)
        rbox('Axle_Corbel', (WHEEL_X, -.2, AXLE_Z - .36), (.5, .3, .3), P['wall_stone'][0], r=.02, amp=.006, chips=1, seed=31, div=.2, group='Stone')
        # plaster right of the bay, round the door
        holes = [(DOOR_X - DOOR_W / 2 - .12, DOOR_X + DOOR_W / 2 + .12, 0., DOOR_H + .14), (X0 - .1, BAY_X1 + .1, 0., SK_TOP)]
        zb = lambda x: FOOT + .02 + .04 * math.sin(x * 2.3 + 5.)
        zt = lambda x: under(x, YF) - .015
        miss = shell(P, 'Plaster_Front', X0, X1, zb, zt, holes, 5., -.04)
        rubble_behind(P, R, 'Wall_Rubble_Front', X0 + .05, X1 - .05, SK_TOP, zt(0.), miss, holes)
        rubble_behind(P, R, 'Wall_Rubble_Front_Low', BAY_X1 + .1, X1 - .05, FOOT - .05, SK_TOP, miss, holes)
        foot(P, R, 'Foot_Front', X0 + .05, X1 - .05, door=(DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2))
        box('Lintel_Front', (DOOR_X, -.04, DOOR_H + .08), (DOOR_W + .4, .18, .18), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
        H5.door2(P, R, DOOR_X, DOOR_W, DOOR_H)
        box('Door_Meeting_Stile', (DOOR_X, .062, (PL + .06 + DOOR_H - .02) / 2), (.06, .03, DOOR_H - PL - .1), P['door'], bevel=.005, seg=1, group='Wood', grain='z')   # closes the gap where the two leaves meet
        for j, (d, w_, h) in enumerate(((.42, DOOR_W + .55, PL / 2), (.0, DOOR_W + .3, PL - .02))):
            rbox('Step', (DOOR_X, -.13 - .2 - d * .8, h / 2), (w_, .4, h), R.choice(P['wall_stone']), r=.03, amp=.008, freq=3., hew=1, chips=1, seed=2510 + j, div=.25, flat='zZ', group='Stone')
        gable_frame(P, 'Front')


def corners(P, R):
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(1.0, 1.4); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.22, .32); a, b = R.uniform(.4, .58), R.uniform(.26, .34)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.03, .045)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(2600 + k))
            k += 1; z += h; turn = 1 - turn


# ------------------------------------------------------------------ the skirt (披簷) with hipped corners
def skirt_tiles(P, name, L, cell):
    """Pan-and-roll tiles over the skirt of a wall L long (wall frame): full width L + 2 SK_OUT at the eave; beyond the wall's ends
    each column stops at the hip line (course by course; the hip tiles cover the steps). Built per LOD, like qx_roof.mono_tiles."""
    eave = Vector((0., -SK_OUT, SK_EAVE)); down = Vector((0., -math.cos(SK_SL), -math.sin(SK_SL))); across = Vector((1., 0., 0.))
    up_n = across.cross(-down).normalized()
    if up_n.z < 0: up_n = -up_n
    nc = max(2, int(round(SK_LEN / .24))); c = SK_LEN / nc
    Wf = L + 2 * SK_OUT; npan = int(round(Wf / RF.PITCH)); pitch = Wf / npan
    xs = [(-(npan - 1) / 2 + j) * pitch for j in range(npan)]
    rolls = [xs[0] - pitch / 2 + i * pitch for i in range(npan + 1)]
    def place(x0): return lambda dx, t, dz: tuple(eave - down * ((1 - t) * RF.N_COURSE * c) + across * (x0 + dx * pitch / RF.PITCH) + up_n * (dz + .035))
    def nk(x, half):
        u = abs(x) - half - L / 2                       # the column's inner edge beyond the wall's end
        if u <= 0: return nc
        return max(0, min(nc, math.ceil(SK_LEN * (1 - u / SK_OUT) / c + .35)))
    for lod, (nu_p, nu_r, grp, mask) in enumerate(((4, 4, 1, 1), (2, 2, 1, 2), (1, 2, 3, 4))):
        V, F, UV, M = [], [], [], []
        for j, x0 in enumerate(xs):
            n = nk(x0, RF.PAN_HW)
            if n: RF.strip(V, F, UV, M, place(x0), 'pan', nu_p, range(n), lambda k, j=j: cell('pan', k, ((j * 7 + k * 3) % 10) / 10), lambda k: k % 3, mask, grp)
        for i, x0 in enumerate(rolls):
            n = nk(x0, RF.ROLL_HW)
            if n: RF.strip(V, F, UV, M, place(x0), 'roll', nu_r, range(n), lambda k, i=i: cell('roll', k, ((i * 5 + k * 3) % 10) / 10), lambda k: (k + 1) % 3, mask, grp)
        RF.uv_part(f'{name}_Tiles_LOD{lod}', V, F, UV, M, P['roof'])
    for x0 in rolls:
        p = eave + across * x0 + down * .006 + up_n * (.035 + RF.ROLL_BASE + RF.LIFT + .02)
        cyl(f'{name}_Eave_Cap', tuple(p), .064, .02, P['eave_cap'], axis='y', verts=12, bevel=.005, group='Stone', detail=1)
    prof = [(-.1, 0.), (.1, 0.), (.09, -.035), (.055, -.066), (.02, -.085), (-.02, -.085), (-.055, -.066), (-.09, -.035)]
    V, F = [], []; n_ = len(prof); k = pitch / RF.PITCH; out = Vector((0., -1., 0.))
    for x0 in xs:
        o = eave + across * x0 + down * .012 + up_n * .012; b = len(V)
        for d_ in (.008, -.008):
            V += [tuple(o + across * (u * k) + out * (d_ - w * .5) + Vector((0, 0, w * .87))) for u, w in prof]
        F += [tuple(b + q for q in range(n_)), tuple(b + n_ + q for q in reversed(range(n_)))]
        F += [(b + q, b + (q + 1) % n_, b + n_ + (q + 1) % n_, b + n_ + q) for q in range(n_)]
    o = mesh(f'{name}_Drip', V, F, P['ridge_tile'], grain='x', group='Stone', uvw=.5)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return up_n


def skirt_side(P, R, side, L, cell, avoid=()):
    """One side of the skirt in its wall frame: ledger, rafters, braces, boards, fascia, tiles, flashing; the hip at the right end."""
    sl = SK_SL; zs = lambda y: SK_TOP + (SK_TOP - SK_EAVE) * y / SK_OUT        # top of the boards at y (y <= 0)
    tag = f'Skirt_{side}'
    with xf(frame(side)):
        box(f'{tag}_Ledger', (0., -.07, SK_TOP - .2), (L, .14, .16), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
        n = max(4, int(L / .5) + 1)
        for i in range(n):
            x = -L / 2 + .12 + (L - .24) * i / (n - 1)
            ym = -(SK_OUT + .02) / 2
            box(f'{tag}_Rafter', (x, ym, zs(ym) - .075), (.075, SK_LEN + .05, .09), P['timber'], bevel=.008, seg=1, rot=(sl, 0, 0), group='Wood', grain='y')
        step = (L - .7) / max(1, round((L - .7) / 1.15))
        xs = [-L / 2 + .35 + step * i for i in range(int(round((L - .7) / step)) + 1)]
        for x in [x for x in xs if not any(a - .12 < x < b + .12 for a, b in avoid)]:   # K4 / cand-2: diagonal braces under the skirt
            along(f'{tag}_Brace', (x, -.04, SK_EAVE - .95), (x, -SK_OUT + .2, zs(-SK_OUT + .2) - .14), .055, P['timber'], verts=6, group='Wood', grain='z')
            ya = -SK_OUT + .12; za = zs(ya) - .2                      # v002: the arm, level from the wall to under the eave's outer rafter
            box(f'{tag}_Brace_Arm', (x, ya / 2, za), (.1, -ya + .02, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='y')
            box(f'{tag}_Brace_Hanger', (x, ya + .02, za - .1), (.11, .11, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
            box(f'{tag}_Brace_Pad', (x, -.035, SK_EAVE - 1.0), (.13, .07, .2), P['timber'], bevel=.006, seg=1, group='Wood', grain='z', detail=1)
        hw, ho = L / 2, L / 2 + SK_OUT                       # boards: a trapezoid, the hips cut at 45 degrees
        Vb = [(-hw, -.0, SK_TOP - .03), (hw, -.0, SK_TOP - .03), (ho, -SK_OUT, SK_EAVE - .03), (-ho, -SK_OUT, SK_EAVE - .03)]
        mesh(f'{tag}_Boards', Vb, [(0, 3, 2, 1)], P['boards'], solid=.03, group='Wood', grain='y', uvw=.8)
        box(f'{tag}_Fascia', (0., -SK_OUT + .02, SK_EAVE - .08), (2 * ho - .04, .035, .12), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
        skirt_tiles(P, tag, L, cell)
        box(f'{tag}_Flashing', (0., -.04, SK_TOP + .07), (L + .08, .1, .12), P['ridge_mortar'], bevel=.02, seg=2, grain='x')
        # the hip at the right-hand corner: a hip rafter under, ridge tiles over the joint, a cap at its foot
        a = Vector((hw, 0., SK_TOP)); b = Vector((ho, -SK_OUT, SK_EAVE))
        RF.sweep_box(f'{tag}_Hip_Rafter', [tuple(a.lerp(b, t) + Vector((0, 0, -.06))) for t in (0., .5, 1.)], .09, .12, P['timber'], group='Wood', grain='y')
        RF.sweep_box(f'{tag}_Hip_Bed', [tuple(a.lerp(b, t) + Vector((0, 0, .11))) for t in (0., .5, 1.02)], .3, .1, P['ridge_mortar'], group='Main', grain='y')
        n = max(3, int(round((b - a).length / .3)))                         # roll tiles down the hip, each lapping the one below
        for j in range(n):
            p0 = a.lerp(b, j / n - .02) + Vector((0, 0, .15 + .012)); p1 = a.lerp(b, (j + 1) / n + .04) + Vector((0, 0, .15))
            along(f'{tag}_Hip_Tile', tuple(p0), tuple(p1), .082 - .004 * (j % 2), P['ridge_tile'], verts=12, group='Stone', grain='z')
        tip = b + Vector((.05, -.05, .15)); d = (b - a).normalized()
        cyl(f'{tag}_Hip_Cap', tuple(tip), .085, .05, P['eave_cap'], axis='x', verts=14, bevel=.006, rot=(0., 0., math.atan2(d.y, d.x)), group='Stone')


# ------------------------------------------------------------------ the upper roof and its ornaments
def upper_roof(P, R, cell):
    VR.configure(**ROOF)
    with xf(RZ(math.pi / 2)):
        QR.build(P, R, cell=cell)
        zr = VR.z(0., 0.)
        for sx in (-1, 1):                               # cand-2: a round tile medallion on a stepped block at each ridge end
            x = sx * (abs(VR.CFG['x0']) + .05)
            rbox('Ridge_End_Block', (x, 0., zr + .26), (.3, .3, .26), P['ridge_mortar'], r=.02, amp=.004, seed=40 + sx, div=.15, group='Main')
            box('Ridge_End_Tile', (x, 0., zr + .41), (.36, .34, .05), P['ridge_tile'], bevel=.008, seg=2, group='Stone', grain='x')
            cyl('Ridge_Medallion', (x, 0., zr + .64), .2, .1, P['ridge_tile'], axis='x', verts=24, bevel=.012, group='Stone')
            cyl('Ridge_Medallion_Boss', (x + sx * .06, 0., zr + .64), .09, .04, P['eave_cap'], axis='x', verts=16, bevel=.006, group='Stone', detail=1)
            box('Ridge_Medallion_Foot', (x, 0., zr + .47), (.12, .2, .1), P['ridge_tile'], bevel=.006, seg=1, group='Stone', grain='x')
    # the long walls' eave infill: timber from the wall plate to the roof boards
    Q.infill(P, 'Eave_Infill_North', (X0, YB - .06), (X0, YF + .06), WTOP, P['timber'], n=24, t=.1, top=under)
    Q.infill(P, 'Eave_Infill_South', (X1, YF + .06), (X1, YB - .06), WTOP, P['timber'], n=24, t=.1, top=under)


# ------------------------------------------------------------------ lantern, weeds
def lantern(P):
    """North wall (K4): a timber arm out of the wall under the skirt, a square timber lantern on an iron hook (v002; v001 a round paper one)."""
    with xf(frame('North')):
        x = LANTERN_N
        box('Lantern_Arm', (x, -.26, SK_EAVE - .2), (.08, .52, .09), P['timber'], bevel=.008, seg=1, group='Wood', grain='y')
        along('Lantern_Arm_Brace', (x, -.03, SK_EAVE - .62), (x, -.4, SK_EAVE - .26), .03, P['timber'], verts=6, group='Wood', grain='z')
        box_lantern(P, x, -.47, SK_EAVE - .25)


def box_lantern(P, x, y, z):
    """v002, as the concept draws it: a square timber-framed lantern, amber paper, a small pyramid roof, on an iron hook."""
    along('Lantern_Hook', (x, y, z), (x, y, z - .1), .007, P['iron'], verts=5, group='Main')
    w, h, zt = .24, .3, z - .17                     # body width, height; zt: top of the body
    zb = zt - h
    V = [(x - .19, y - .19, zt), (x + .19, y - .19, zt), (x + .19, y + .19, zt), (x - .19, y + .19, zt), (x, y, zt + .1)]
    mesh('Lantern_Roof', V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], P['timber'], solid=.012, group='Wood', grain='x')
    cyl('Lantern_Finial', (x, y, zt + .1), .018, .04, P['timber'], axis='z', verts=8, bevel=.004)
    box('Lantern_Paper', (x, y, zb + h / 2), (w - .02, w - .02, h - .02), P['lantern_paper'], bevel=.003, seg=1, group='Main', grain='z')
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('Lantern_Post', (x + sx * w / 2, y + sy * w / 2, zb + h / 2), (.026, .026, h + .02), P['timber'], bevel=.004, seg=1, group='Wood', grain='z')
    for zz in (zb + .012, zt - .012):
        for sx, sy, lx, ly in ((0, -1, w, .022), (0, 1, w, .022), (-1, 0, .022, w), (1, 0, .022, w)):
            box('Lantern_Rail', (x + sx * w / 2, y + sy * w / 2, zz), (lx, ly, .024), P['timber'], bevel=.003, seg=1, group='Wood', grain='x')
    for k in (1, 2):                                # thin bars over the paper: a 3 x 3 lattice on each face
        q = -w / 2 + k * w / 3
        zz = zb + k * h / 3
        for sx, sy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            ox, oy = (q, sy * (w / 2 - .003)) if sx == 0 else (sx * (w / 2 - .003), q)
            box('Lantern_Bar', (x + ox, y + oy, zb + h / 2), (.009, .009, h - .02), P['timber'], bevel=0., group='Wood', grain='z', detail=1)
            bx, by = (w - .02, .009) if sx == 0 else (.009, w - .02)
            box('Lantern_Bar', (x + sx * (w / 2 - .003), y + sy * (w / 2 - .003), zz), (bx, by, .009), P['timber'], bevel=0., group='Wood', grain='x', detail=1)
    box('Lantern_Tray', (x, y, zb - .012), (w + .05, w + .05, .024), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')


def weeds(P, R):
    for _ in range(70):
        x, y = R.choice(((X0 - .26, R.uniform(YF, YB)), (X1 - (-.26), R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .24), (R.uniform(DOOR_X + 1.1, X1), YF - .22)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .34), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - (DOOR_W + .55) / 2, DOOR_X + (DOOR_W + .55) / 2, YF - .87, YF - .13, 0., PL / 2 - .02)
    prism(DOOR_X - (DOOR_W + .3) / 2, DOOR_X + (DOOR_W + .3) / 2, YF - .53, YF - .13, 0., PL - .02)
    return V, F


def build(P):
    R = random.Random('QB01a'); Q.PL = PL; Q.FOOT_TOP = FOOT; H5.PL = PL
    def cell(kind, side, x, k, r):
        patch = math.sin(x * 1.4 + side * 1.1) * math.sin(k * .7 + x * .9 + side) + .5 * math.sin(x * 3.7 + k * 1.3)
        return (2 if patch > .15 + r * .5 or (k < 2 and r < .45) else 3 if r > .9 else 1 if r < .33 else 0) + (4 if kind == 'roll' else 0)
    upper_roof(P, R, cell)
    long_wall(P, R, 'North', [(WIN_N, .95, 1.45, 2.5, 'window')], peel=.04, seed=1., lit=(WIN_N,))
    long_wall(P, R, 'South', [(.9, 1.0, 1.4, 2.5, 'window')], peel=.0, seed=2.)
    gable_wall(P, R, 'Back', [(0., 1.0, 1.4, 2.5, 'window')], peel=.02, seed=3., lit=(0.,))
    front_wall(P, R)
    corners(P, R)
    AV = {'North': ((WIN_N - .7, WIN_N + .7), (LANTERN_N - .35, LANTERN_N + .35)), 'South': ((.3, 1.5),), 'Back': ((-.6, .6),),
          'Front': ((DOOR_X - .9, DOOR_X + .9), (X0, -1.85))}               # the flume's wall arms stand at the front's north end
    for side, L in (('Front', W), ('Back', W), ('North', D), ('South', D)):
        skirt_side(P, R, side, L, avoid=AV[side], cell= lambda kind, k, r: (2 if (k < 2 and r < .35) or r < .12 else 0 if r < .62 else 1 if r < .9 else 3) + (4 if kind == 'roll' else 0))
    lantern(P); weeds(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    socket('Socket_Wheel_Axle', (WHEEL_X, YF - WHEEL_OUT, AXLE_Z))            # QB01b's origin goes here, its X axis along house -Y
    socket('Socket_Vine_North', (X0 - .02, YB - 1.2, FOOT))                    # QB02 vines (batch 2), on the K4 wall's far end
    socket('Socket_Vine_Front', (X1 - .3, YF - .02, FOOT))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qbmill')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村水磨坊 QB01a（工作包 2026-12-04 B 第一批）：牆 6 × 8 m，一層。正面（落點圖紅邊、朝西南西）是 6 m 的山牆：右邊雙扇木門與兩級石階，左邊木板壁磨坊間、水輪軸從這裡進牆；'
        '8 m 長牆朝北對 K4：一扇亮燈的木格窗、窗旁木臂掛紙燈籠。重簷：上層黛瓦兩坡頂（屋脊順長邊，前後山牆有木架和灰泥，脊端圓形脊飾），下層一圈披簷繞過四個轉角（轉角做成戧脊）。'
        '牆是石砌牆心＋1.2 cm 灰泥殼（v003），剝落處真的缺一塊、露出後面的灰色小石塊：沿牆腳一條參差的剝落帶、牆角和簷下零星缺口、牆面多處手掌大小的碎缺，整面斑駁（v004 加重：粉白斑、污漬、流痕、深色斑點、細坑點）；0.5 m 亂石牆腳凸出牆面。水輪與水槽是 QB01b（Socket_Wheel_Axle），藤蔓是 QB02（留 Socket_Vine_*）。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H24_RoadEast2'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note', 'method', 'kind', 'slot', 'based_on')}
    ASSETS['QB01a_MillHouse'] = dict(common, kind='qbmill', ver='v005', tex_atlas={'Main': 4096, 'Wood': 4096, 'Stone': 4096}, zh='青溪村水磨坊 QB01a 房子', palette=palette, build=build, limit=(8.4, 10.3, 8.),
                                     box=((-4.2, -5.15, 0.), (4.2, 5.15, 8.0)), slot='A1_QingxiVillage_WaterMill',
                                     ref='QB01a/QB01a-cand-2', reference='art/references/QB01a/ (AI three-view, Codex image_gen; proportions from the work pack and the greybox g7)',
                                     slot_xy=(-61., 70.), rot_z_deg=-70., note=NOTE,
                                     method='procedural mesh construction (art/source/qingxi-mill-vines-b/qb01_mill.py on village-houses-b qx_house.py, qx_roof.py, vh_roof.py); '
                                            'plaster shell after docs/standards/material-kit ct_mats (plaster_shell, plaster_mat); procedural shaders baked to three atlases '
                                            '(Main 4096, Stone 4096, Wood 4096; v002: plaster shader on the wall-frame attribute qb_wco, Emission map wired); roof tiles on the shared 1024 QX3 tile texture (village-houses-b/QX_Shared)',
                                     based_on='new building (work pack 2026-12-04 QB01); walls, roof and materials shared with the A1 village houses (village-houses-b)')


def qb_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(0., y) for y in (YF + .6, 0., YB - .6)]
    check('ridge_along_long_walls', all(ridge) and max(ridge) - min(ridge) < .15 and 6.3 < min(ridge) < 7.2, {'ridge_top_m': ridge})
    sk = {s: down(*p, z=SK_EAVE + .4) for s, p in (('front', (2.2, YF - .85)), ('back', (0., YB + .85)), ('north', (X0 - .85, 1.)), ('south', (X1 + .85, -1.)))}
    check('skirt_round_four_walls', all(v is not None and SK_EAVE - .05 < v < SK_EAVE + .35 for v in sk.values()), {'skirt_near_eave_m': sk})
    up = [down(x, 0.) for x in (X0 - .8, X1 + .8)]
    check('upper_eave_over_skirt', all(v is not None and v > SK_EAVE + .45 for v in up), {'upper_roof_0_8m_out_m': up})
    hips = [down(x * (abs(X0) + .6), y * (abs(YF) + .6), SK_TOP + .6) for x, y in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
    check('skirt_corners_covered', all(v is not None and v > SK_EAVE - .05 for v in hips), {'corner_m': hips})
    d = hit((DOOR_X, -12., PL + 1.), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .25, {'door_y_m': d})
    st = [down(DOOR_X, YF - y, 1.) for y in (.33, .67)]
    check('two_steps_to_door', st[0] is not None and st[1] is not None and st[0] - st[1] > .08, {'step_tops_m': st})
    wn = hit((-12., -WIN_N, 2.), (1, 0, 0), 0); check('north_window_k4', wn is not None and abs(wn - X0) < .25, {'window_x_m': wn})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 18 for i in range(19)] for y in [YF + .05 + (YB - YF - .1) * j / 24 for j in range(25)] if (down(x, y) or 0) < 3.9]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge, 'skirt_m': sk}
