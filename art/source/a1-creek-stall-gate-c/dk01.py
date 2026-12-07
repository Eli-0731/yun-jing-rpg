"""DK01 creekside wooden platform (C's 11/28 A1 pack, batch B; concept 4, lower left), on Josh's village-houses-b kit.

Work pack: 3 x 1.5 m, deck 0.4 m above the water; four timber piles into the water; boards with gaps, worn round edges, the half over
the water darker (damp). Origin: footprint centre, z = 0 is the WATER SURFACE (the piles go on down into the creek bed, so the lowest
point is at z = PILE_Z, not 0). The long axis is Y: the water end faces -Y (the front), the land end (+Y) rests on a flat bank stone.

Build, bottom up: four square piles (two at the water end standing 0.26 m proud of the deck as mooring posts, two mid-way flush under
it); two side stringers along Y pegged to the piles' inner faces and resting on the bank stone; three cross bearers on the stringers;
seven deck boards along Y, each its own length, a little crooked, cupped and worn, with 1-2 cm gaps, held by wooden pegs.
DK01_01 follows the concept. DK01_02 is an older one: a lower step board at the water end on two short legs, one board replaced
(paler new wood), a rope tied round the left mooring post, a little more moss.
Materials: vh_wood old_wood (the VH timber family) for the deck and frame, darkened toward the water end by a damp mask along -Y;
cr_mats wood for the piles (water mark, algae band, moss); cr_mats stone for the bank stone.
"""
import math, random
from mathutils import Vector
from ti_core import S, cyl, socket
from cr_parts import rbox, between, rope
import fr_parts as FP
import ti_mats as tm
from photo_tex import photo_wood, photo_stone   # v002: photo-scanned wood / stone over the kit materials
import cr_mats as cm
import vh_wood as vw

L, W = 3.0, 1.5                     # deck length (Y) and width (X)
DECK = .40                          # deck top above the water
PT = .045                           # board thickness
NB = 7                              # boards
BEAR_H, STR_H = .085, .12           # bearer and stringer depths
PILE = .15                          # pile section
PX = W / 2 - .06                    # pile centre |x| (the outer face 0.015 m past the deck edge)
PILE_Y = (-L / 2 + .12, .55)        # water-end and shore-side piles
PILE_Z = -.72                       # pile foot (in the creek bed)
POST_UP = .26                       # mooring posts above the deck
BANK_Y = L / 2 - .32                # bank stone centre
STEP_Z = .18                        # DK01_02 landing top
V = {}


# ------------------------------------------------------------------ materials
def dampen(m, a, b, amount=.5, green=.22, rough=.22, axis='Y'):
    """Darken toward the water: factor 0 at world axis = a, 1 at b (with a noisy, wavy front); a little algae green and a wet sheen."""
    g = tm.G(m); nt = m.node_tree
    oc, orr = nt.nodes['OUT_COLOR'], nt.nodes['OUT_ROUGH']
    col, rsrc = oc.inputs['Color'].links[0].from_socket, orr.inputs[0].links[0].from_socket
    P = g.geo('Position'); sep = g.node('ShaderNodeSeparateXYZ'); g.link(P, sep.inputs[0])
    wob = g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 2.2, 3, .55), .5), .55)
    f = g.maprange(g.math('ADD', sep.outputs[axis], wob), a, b)
    col = g.mul(g.math('MULTIPLY', f, amount), col, (.42, .4, .38))
    alg = g.maprange(g.noise(P, 7.0, 3, .6), .5, .7)
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', f, alg), green), col, (.045, .06, .028))
    g.link(col, oc.inputs['Color'])
    g.link(g.math('SUBTRACT', rsrc, g.math('MULTIPLY', f, rough)), orr.inputs[0])
    return m


def palette():
    P = {}
    P['deck'] = dampen(vw.old_wood('Deck_Board', (.065, .045, .03), (.2, .148, .1), weather=(.18, .165, .145), grey=.5, ground_h=0., checks=1.3, wear=.55),
                       .35, -.75)
    P['deck_new'] = dampen(vw.old_wood('Deck_Board_New', (.11, .075, .045), (.27, .19, .115), weather=(.2, .18, .15), grey=.2, ground_h=0., checks=.6, wear=.4),
                           .35, -.75, amount=.35)
    P['frame'] = dampen(vw.old_wood('Frame_Timber', (.042, .03, .02), (.12, .09, .062), weather=(.13, .12, .105), grey=.4, ground_h=0., period=.05),
                        .6, -.6, amount=.45)
    P['pile'] = cm.wood('Pile_Timber', (.036, .027, .019), (.115, .088, .062), wet_z=.04, ground_h=0., moss=True, moss_amt=.8, grey=.4, grey_grain=True)
    P['stone'] = cm.stone('Bank_Stone', light=(.16, .15, .135), dark=(.07, .066, .058), ochre=(.2, .18, .14), moss=1., wet_z=.03, lichen=.6, crack=.5)
    # v002: photo-scanned wood fibre and checks along each board / beam, photo stone on the bank stone
    for k in ('deck', 'deck_new', 'frame'): photo_wood(P[k], 'Wood062', along=1.8, across=.45, contrast=1.15, sat=.5, bump=.55)
    photo_wood(P['pile'], 'Wood060', along=1.4, across=.4, contrast=1.1, sat=.5, bump=.5)
    photo_stone(P['stone'], 'Rock020', .9, contrast=1.3, bump=.7, bump_dist=.005)
    P['peg'] = vw.old_wood('Peg_Wood', (.04, .03, .021), (.11, .085, .06), grey=.3, ground_h=0.)
    P['rope'] = tm.straw('Rope_Fibre', (.2, .155, .09), (.08, .062, .036))
    P['grass'] = cm.weed_leaf('Bank_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    P['moss'] = cm.moss_tuft('Post_Moss', soft=True)
    return P


# ------------------------------------------------------------------ parts
def piles(P, R):
    for i, y in enumerate(PILE_Y):
        top = DECK + POST_UP if i == 0 else DECK - PT - BEAR_H
        for sx in (-1, 1):
            x = sx * PX + R.uniform(-.008, .008); lean = (R.uniform(-.012, .012), R.uniform(-.01, .01))
            h = top - PILE_Z
            rbox(f'Pile_{i}_{"LR"[sx > 0]}', (x, y, PILE_Z + h / 2), (PILE * R.uniform(.95, 1.05), PILE * R.uniform(.95, 1.05), h), P['pile'],
                 r=.018, amp=.004, chips=2 if i == 0 else 0, hew=4, seed=R.randrange(999), skew=lean, group='Wood', grain='z', div=.08)
            if i == 0:   # weathered, split post top
                rbox(f'Pile_Cap_{"LR"[sx > 0]}', (x + lean[0], y + lean[1], top + .004), (PILE * .82, PILE * .82, .02), P['pile'], r=.008, amp=.003,
                     seed=R.randrange(999), group='Wood', grain='z', detail=1)


def frame(P, R):
    zs = DECK - PT - BEAR_H - STR_H / 2
    for sx in (-1, 1):
        x = sx * (PX - PILE / 2 - .045)
        between(f'Stringer_{"LR"[sx > 0]}', (x, -L / 2 + .04, zs), (x, L / 2 - .1, zs + .008), .09, STR_H, P['frame'], r=.014, amp=.003, chips=2,
                seed=R.randrange(999), group='Wood', div=.08)
        for i, y in enumerate(PILE_Y):     # through-pegs into the piles
            cyl(f'Peg_Pile_{i}', (sx * PX, y, zs), .017, PILE + .035, P['peg'], axis='x', verts=8, group='Wood', detail=1)
    zb = DECK - PT - BEAR_H / 2
    for k, y in enumerate((PILE_Y[0] + PILE / 2 + .06, (PILE_Y[1] + BANK_Y) / 2 - .05, BANK_Y - .02)):
        wx = W / 2 + (.06 if k else -.02)
        between(f'Bearer_{k}', (-wx, y, zb + R.uniform(-.004, .004)), (wx, y + R.uniform(-.02, .02), zb), .1, BEAR_H, P['frame'], r=.014, amp=.003,
                chips=3, seed=R.randrange(999), group='Wood', div=.08)
        V.setdefault('bearers', []).append(y)


def boards(P, R):
    gap = .016; bw = (W - gap * (NB - 1)) / NB
    z = DECK - PT / 2
    for i in range(NB):
        x = -W / 2 + bw / 2 + i * (bw + gap) + R.uniform(-.004, .004)
        y0 = -L / 2 + R.uniform(0., .07); y1 = L / 2 - R.uniform(0., .09)
        if V['var'] == 2 and i == 0: y0 += .16                   # a short board at the water end
        mat = P['deck_new'] if V['var'] == 2 and i == 4 else P['deck']
        w_ = bw * R.uniform(.94, 1.0)
        twist = R.uniform(-.006, .006); cup = R.uniform(.002, .005); sag = R.uniform(.0, .006)
        def warp(q, w_=w_, twist=twist, cup=cup, sag=sag, ln=y1 - y0):
            t = q.x / (ln / 2)                                   # along the board (local x)
            q.z += twist * t * (q.y / (w_ / 2)) + cup * (q.y / (w_ / 2)) ** 2 - sag * (1 - t * t)
        rbox(f'Board_{i}', (x, (y0 + y1) / 2, z + R.uniform(-.003, .003)), (y1 - y0, w_, PT), mat, r=.012, amp=.0025, freq=4., chips=R.randint(1, 3),
             seed=R.randrange(999), rot=(0, 0, math.pi / 2), warp=warp, group='Wood', div=.08)
        for y in V['bearers']:
            if y0 + .05 < y < y1 - .05:
                for dx in (-bw * .25, bw * .25):
                    cyl('Board_Peg', (x + dx, y + R.uniform(-.01, .01), DECK + .001), .011, .012, P['peg'], verts=8, group='Wood', detail=2)


def bank(P, R):
    top = DECK - PT - BEAR_H - STR_H                     # the stringers rest on its flat top
    rbox('Bank_Stone', (R.uniform(-.03, .03), BANK_Y + .02, top - .26), (W + .35, .62, .52), P['stone'], r=.06, amp=.02, freq=3., chips=4, hew=5,
         seed=7, group='Stone', taper=(.92, .88), div=.06, flat='Z')
    for k, (x, y, s) in enumerate(((-1.0, BANK_Y - .2, .12), (.98, BANK_Y + .12, .14), (.7, BANK_Y - .4, .08), (-.78, BANK_Y + .34, .1))):
        FP.pebble('Bank_Pebble', (x, y, -.02), s, P['stone'], seed=31 + k, flat=.45, group='Stone')


def extras(P, R):
    if V['var'] == 2:
        # a lower landing at the water end, between the mooring posts: short boards on a cross bearer pegged to the posts' front faces
        # and a front bearer on two short legs
        zs = STEP_Z; y0 = PILE_Y[0] - PILE / 2; dy = .44; nb = 6; bw = 1.16 / nb
        zb = zs - .022 - .035
        between('Step_Bearer_Back', (-PX - .05, y0 - .035, zb), (PX + .05, y0 - .035, zb), .07, .07, P['frame'], r=.01, chips=2, seed=44, group='Wood')
        between('Step_Bearer_Front', (-.5, y0 - dy + .05, zb), (.5, y0 - dy + .05, zb), .07, .07, P['frame'], r=.01, chips=2, seed=45, group='Wood')
        for sx in (-1, 1):
            rbox(f'Step_Leg_{"LR"[sx > 0]}', (sx * .4, y0 - dy + .05, (zb - .035 + PILE_Z) / 2), (.09, .09, zb - .035 - PILE_Z), P['pile'], r=.012, amp=.003,
                 hew=3, seed=40 + sx, group='Wood', grain='z')
            cyl('Peg_Step', (sx * PX, y0 - .035, zb), .015, .1, P['peg'], axis='y', verts=8, group='Wood', detail=1)
        for i in range(nb):
            x = -.58 + bw / 2 + i * bw + R.uniform(-.004, .004)
            rbox('Step_Board', (x, y0 - dy / 2 - R.uniform(0, .02), zs - .022 + R.uniform(-.003, .003)), (dy + R.uniform(-.03, .02), bw - .014, .044), P['deck'],
                 r=.011, amp=.0025, chips=1, seed=60 + i, rot=(0, 0, math.pi / 2), group='Wood', div=.08)
        # rope: a few turns round the left post, a loose tail hanging down to the step
        px, py = -PX, PILE_Y[0]; z0 = DECK + .14
        for t in range(3):
            pts = [(px + (PILE / 2 + .012) * math.cos(a), py + (PILE / 2 + .012) * math.sin(a), z0 - t * .028 + a * .004) for a in
                   [i / 10 * math.tau for i in range(11)]]
            rope('Mooring_Rope', pts, .011, P['rope'], group='Wood', detail=1, curve=3)
        rope('Mooring_Rope_Tail', [(px + PILE / 2 + .01, py - .03, z0 - .07), (px + .14, py - .12, DECK - .02), (px + .24, py - .26, zs + .05),
                                   (px + .42, py - .34, zs + .012)], .011, P['rope'], group='Wood', detail=1)
    # moss and algae on the piles at the water line, grass at the land end
    for i, y in enumerate(PILE_Y):
        for sx in (-1, 1):
            FP.moss_patch('Pile_Moss', (sx * (PX + PILE / 2 + .002), y, .06 + R.uniform(0, .08)), (sx, 0, 0), .05, P['moss'], seed=R.randrange(99), detail=1)
    for _ in range(14 if V['var'] == 1 else 20):
        x = R.uniform(-W / 2 - .3, W / 2 + .3); y = BANK_Y + R.uniform(-.1, .45)
        if abs(x) < W / 2 - .05 and y < L / 2 - .02: continue
        FP.grass_tuft('Bank_Grass', (x, y, .05), R.randint(4, 8), R.uniform(.15, .32), P['grass'], R, lean=.35, detail=1, spread=.03)


def collision():
    Vv, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(Vv, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(-W / 2 - .04, W / 2 + .04, -L / 2, L / 2, PILE_Z, DECK)
    for sx in (-1, 1):
        prism(sx * PX - PILE / 2, sx * PX + PILE / 2, PILE_Y[0] - PILE / 2, PILE_Y[0] + PILE / 2, DECK, DECK + POST_UP)
    if V['var'] == 2:
        prism(-.6, .6, PILE_Y[0] - PILE / 2 - .46, PILE_Y[0] - PILE / 2, PILE_Z, STEP_Z)
    return Vv, F


def build_for(var):
    def build(P):
        V.clear(); V['var'] = var
        R = random.Random(f'DK01_0{var}')
        piles(P, R); frame(P, R); boards(P, R); bank(P, R); extras(P, R)
        socket('Socket_WaterEnd', (0., -L / 2 - (.3 if var == 2 else 0.), DECK if var == 1 else STEP_Z), rot=(0, 0, math.pi))
        socket('Socket_LandEnd', (0., L / 2, DECK))
        S['collision_mesh'] = collision()
        S['prop'] = dict(kind='dk01')
    return build


def checks(aid, check, cfg):
    from vl_checks import _bvh
    import ti_pipeline as pl
    objs = [o for g, o in S['lods'][0].items() if not g.startswith('Detail_')]
    cast = _bvh(objs)
    gap = .016; bw = (W - gap * (NB - 1)) / NB
    tops = []
    for i in (1, 3, 5):
        x = -W / 2 + bw / 2 + i * (bw + gap)
        for y in (-1.0, 0., 1.0):
            h = cast((x, y, 3.), (0, 0, -1)); tops.append(round(h[0].z, 3) if h else None)
    ok = all(t is not None and abs(t - DECK) < .03 for t in tops)
    check('deck_top_0p4_above_water', ok, {'deck_heights_m': tops, 'design_m': DECK, 'tolerance_m': .03, 'probes': 'board centres 1, 3, 5 at y -1, 0, 1'})
    import numpy as np
    pts = []
    for o in objs:
        co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3) + np.array(o.location)
        pts.append(co[(co[:, 2] > DECK - PT + .004) & (co[:, 2] < DECK + .01)])
    d = np.concatenate(pts); lo, hi = d.min(axis=0), d.max(axis=0)
    check('deck_3_by_1p5', abs((hi[1] - lo[1]) - L) < .1 and abs((hi[0] - lo[0]) - W) < .1,
          {'deck_length_y_m': round(float(hi[1] - lo[1]), 3), 'deck_width_x_m': round(float(hi[0] - lo[0]), 3), 'design': [L, W],
           'note': 'measured on the deck layer only (z within the board thickness); bank stone, pebbles and grass reach wider'})
    return {'deck_top_m': DECK, 'water_z_m': 0.}


NOTE1 = ('溪邊木平台（照概念圖 4 左下；三視圖 {ref}）：板面 3 × 1.5 m、高出水面 0.4 m；z = 0 是水面，四根方木樁往下插到 z = {pz} m（溪底）。'
         '水端兩根木樁高出板面 0.26 m 當繫船柱，中段兩根在板下；兩條縱向擱柵用木銷釘在樁內側、岸端擱在一塊扁平岸石上，上面三道橫梁、七片順向木板（長短不一、略翹、'
         '邊緣磨圓、板縫 1.6 cm、木銷固定）。靠水那一半顏色深、帶一點青苔色（潮濕）；木樁在水線有水痕和苔。')
NOTE2 = ('溪邊木平台（舊一點的一座；三視圖 {ref}）：同 DK01_01 的平台，水端多一級低踏板（z 約 0.2 m，兩支短腳），一片換過的新板（顏色淺），'
         '左邊繫船柱繞著一段麻繩、垂到踏板；水端最外一片板短一截。')


def register(ASSETS):
    common = dict(zh='溪邊木平台', kind='dk01', palette=palette, tex=1024, ver='v001', ref='DK01/DK01-cand-2', slot='A1_QingxiVillage_CreekPlatform',
                  minTier='standard', clamp_max=.03, base_z=PILE_Z, atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']},
                  origin='footprint centre; z = 0 is the water surface (the piles reach down to z = %.2f in the creek bed); the water end faces -Y' % PILE_Z,
                  based_on='concept 4 (lower left, the plank landing by the bridge) and the DK01 sizes; materials and part builders from art/source/village-houses-b/ (Josh)',
                  method=('procedural mesh construction (art/source/a1-creek-stall-gate-c/dk01.py on the village-houses-b kit: vh_wood timber, cr_parts boards '
                          'and stones); procedural shaders baked to one 1024 atlas'))
    ASSETS['DK01_01_CreekPlatform'] = dict(common, build=build_for(1), limit=(2.4, 3.6, 1.4), box=((-1.2, -1.75, PILE_Z), (1.2, 1.85, DECK + POST_UP + .05)),
                                            note=NOTE1.format(ref='DK01-cand-2', pz=PILE_Z))
    ASSETS['DK01_02_CreekPlatformStep'] = dict(common, zh='溪邊木平台（帶踏板）', build=build_for(2), limit=(2.4, 4.0, 1.4),
                                               box=((-1.2, -2.15, PILE_Z), (1.2, 1.85, DECK + POST_UP + .05)), note=NOTE2.format(ref='DK01-cand-2'))
