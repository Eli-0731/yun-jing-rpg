"""Qingxi village houses (work pack docs/execution/2026-12-01/B-150h-A1-16-houses-match.md): each house where the placement plan puts
it, like the house at that place in the concept views, at VH04's quality. Batch A sample: H08 (lane 1).

H08, lane 1 (18.17, -37.25), 8 x 6 m lot, one storey, front (the plan's red edge) towards the lane. Three-view:
art/references/H08/H08-cand-1.png (AI, Codex image_gen, chosen of three; proportions from the work pack's sizes).
Which side each concept camera sees (camera positions in a1_houses_cameras.json turned into the house's frame, qx_match.py):
  H1 (34 m, west)  -> the west gable: off-white wall, a plank door under a small tiled hood on two braces, a flowering climber right of it
  E1 / E2 / E3 / A2 (65-73 m, back and back-west) -> the back: an open timber shed with herbs hung from its beam and a teapot (E3), a
                    lattice window (E2), jars, baskets and greenery (E1)
  P4 (56 m, east)  -> the east gable: a beige cloth awning on bamboo poles over a rack of green and purple herb bundles, baskets, jars
  T2 (72 m, front) -> the front: plaster and rubble, two lattice windows
Origin: centre of the lot at ground level, front -Y.

Main body 5.2 x 3.04 m (walls' outer faces) on a 0.35 m rubble footing, its ridge along x so the long eave faces the lane. Lime plaster
peeling to rubble over a tall rubble dado, timber corner posts, wall plates and a middle rail. Roof: the QX joinery (qx_roof.py:
rafters behind a fascia, drip tiles, eave caps, verge rolls, a high stacked ridge) on darker tiles; the door hood and the back shed are
tiled the same way.
"""
import math, random
import bmesh
from mathutils import Vector
from ti_core import S, box, cyl, mesh, socket, xf, T, RZ, RX, RY, lathe, torus, tube
from cr_parts import rbox, sheet, rope
import cr_mats as cm
import qx_stone as QS
import mk_mats as mm
import fr_parts as FP
import vl_mats
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
import qx_roof as QR
import qx_rubble as QB
from vh_court import along, slab, plinth_rect, clay_jar, bamboo_basket, bamboo_tray

# ------------------------------------------------------------------ layout (metres; front -Y)
WT = .3
X0, X1 = -3.0, 2.2                     # gable walls' outer faces (west, east)
YF, YB = -1.92, 1.12                    # front and back walls' outer faces
XC, YC = (X0 + X1) / 2, -.4            # roof centre (ridge line y)
PL, WTOP = .35, 3.1                    # floor (top of the footing), top of the wall plates
ROOF = dict(z0=2.9, rise=1.5, depth_front=2.52, depth_back=2.52, xh=2.9, lift_eave=.1, lift_end=.02)
DOOR_Y, DOOR_W, DOOR_H = -1.05, .9, 2.15          # west door: world y centre, clear width, head
WIN_F = ((-1.75, 1.1), (.95, 1.1))     # front windows: world x centre, width (sill 1.0, head 2.05)
WIN_B = (-.6, 1.2, .95, 2.05)          # back window (inside the shed): world x, width, sill, head
WIN_E = (.35, .6, 1.6, 2.2)            # small east window above the stall: world y, width, sill, head
# back lean-to shed (open)
SB = 2.75                              # outer posts' line (y)
SXP = (-3.05, -1.3, .45, 2.25)         # posts' x
SH_TOP, SH_LOW = 2.72, 2.12            # top of its boards at the back wall, at its eave
SH_EAVE = 2.95
# east stall
ST_X = 3.75                            # awning's outer bar (x)
ST_Y = (-1.75, .95)                    # awning's extent along the gable
ST_Z0, ST_Z1 = 2.5, 2.0                # fixed to the gable; its outer bar


def palette():
    P = vl_mats.palette('elderly')
    vw.apply(P, 'elderly')
    # warm brown weathered timber (cand-1: shed posts and door), lighter than the near-black VL 'elderly' family
    P['timber'] = vw.old_wood('QX_Timber', (.077, .044, .023), (.17, .1, .056), weather=(.17, .135, .1), grey=.35)
    P['door'] = vw.old_wood('QX_Door', (.070, .038, .019), (.15, .084, .042), weather=(.15, .115, .08), grey=.25)
    P['boards'] = vw.old_wood('QX_Boards', (.070, .044, .026), (.14, .088, .052), weather=(.15, .12, .09), grey=.3, ground_h=0.)
    P['plank'] = vw.old_wood('QX_Plank', (.07, .042, .023), (.19, .115, .065), weather=(.18, .145, .105), grey=.3, ground_h=0.)
    P['roof'] = QR.use_qx_tiles()
    P['ridge_mortar'] = cm.stone('QX_Ridge_Mortar', light=(.135, .112, .084), dark=(.075, .062, .047), ochre=(.13, .105, .07), moss=1.2, crack=.2, lichen=.5)
    P['mortar'] = cm.stone('QX_Mortar', light=(.36, .29, .2), dark=(.24, .19, .13), ochre=(.32, .24, .15), moss=.7, crack=0., lichen=.2)
    P['ridge_tile'] = QR.ridge_tile_mat()
    P['tile'] = P['ridge_tile']; P['eave_cap'] = QR.eave_cap_mat()
    # rubble in warm grey-brown with moss (the concept's dado and footing), not the blue-grey of the VL kit;
    # qx_stone (2026-12-05): cr_mats.stone read as plastic here (weak relief, one even tone per stone)
    P['stone'] = [QS.stone(f'Rubble_Stone_{i}', light=l, dark=d, ochre=(.34, .25, .15), moss=m_, lichen=.7, crack=.5)
                  for i, (l, d, m_) in enumerate((((.4, .345, .27), (.19, .16, .125), .85), ((.36, .3, .22), (.165, .135, .1), .75)))]
    P['wall_stone'] = P['stone'] + [QS.stone('Dado_Stone_Warm', light=(.44, .35, .25), dark=(.22, .17, .12), ochre=(.42, .29, .16), moss=.6, lichen=.5, crack=.5),
                                    QS.stone('Dado_Stone_Dark', light=(.25, .225, .19), dark=(.115, .1, .085), ochre=(.26, .2, .13), moss=.9, lichen=.6, crack=.5)]
    P['weave_tray'] = mm.weave('Tray_Weave', (.38, .28, .14), (.1, .07, .036), reed=.012, block=.036, green_cast=.12, wobble=.006, strip_var=.42)
    P['weave_basket'] = mm.weave('Basket_Weave', (.3, .22, .11), (.11, .078, .04), reed=.016, block=.03, plain=True, green_cast=.04, wobble=.004)
    P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.08, .078, .05), straw=(.27, .22, .13))
    P['pole'] = mm.bamboo('Bamboo_Pole', green=(.09, .085, .045), straw=(.3, .23, .12))
    P['twine'] = mm.hemp('Hemp_Twine', (.18, .13, .065), twist=220.0)
    # the shed's floor is dry trodden earth: packed_earth's own levels are a ditch bank's, wet (glossy) below z .17
    P['shed_earth'] = cm.packed_earth('QX_Shed_Earth', dark=(.10, .076, .05), light=(.24, .18, .115), rough=.92, wet_top=-1., wet_low=-2., dry_low=-.1, dry_top=0.)
    P['canvas'] = cm.canvas('Awning_Canvas', base=(.24, .175, .1), stain=(.12, .08, .045), faded=.3, dirt=1.1, seams=(.5,), spots=.4)
    P['herb_green'] = cm.weed_leaf('Herb_Dry_Green', (.16, .19, .05), (.3, .34, .09), (.45, .42, .15))
    P['herb_purple'] = cm.weed_leaf('Herb_Dry_Purple', (.14, .07, .16), (.3, .17, .34), (.42, .3, .45))
    P['herb_stem'] = cm.weed_leaf('Herb_Stem_Straw', (.12, .1, .04), (.25, .2, .09), (.32, .27, .13))
    P['vine_leaf'] = cm.weed_leaf('Climber_Leaf', (.03, .055, .018), (.08, .14, .04), (.15, .2, .06))
    P['vine_stem'] = cm.wood('Climber_Stem', (.04, .03, .02), (.1, .08, .055), grey=.3, ground_h=0.)
    P['flower'] = cm.weed_leaf('Climber_Flower', (.55, .3, .34), (.75, .52, .55), (.85, .74, .72))
    P['iron_pot'] = vl_mats.iron('Teapot_Iron')
    # warmer, more worn lime than the VL 'elderly' wall: the concept's cream plaster peels in big flakes down to the rubble
    P['plaster'] = vl_mats.plaster('QX_Lime_Plaster', peel=.55, grime=1.05, damp=1.25, tone=.95, cracks=1.3, seed=(3.1, 7.7, 1.9), lime=((.68, .54, .385), (.5, .375, .245)),
                                  under=dict(rubble=5.2, c1=(.33, .26, .175), c2=(.24, .19, .13), mortar=(.17, .13, .088)))
    return P


# ------------------------------------------------------------------ walls
def under_world(wx, wy):
    """Underside of the main roof boards above (wx, wy)."""
    return VR.under(wx - XC, wy - YC)


# ((x, y), angle, length, openings (local cx, w, sill, head, kind), posts at ends). Local +y points into the house; local x runs along
# world +x (front), -x (back), +y (east), -y (west).
WALLS = {
    'Front': ((XC, YF), 0., X1 - X0, [(x - XC, w, 1.0, 2.05, 'window') for x, w in WIN_F], (1, 1)),
    'Back': ((XC, YB), math.pi, X1 - X0, [(-(WIN_B[0] - XC), WIN_B[1], WIN_B[2], WIN_B[3], 'window')], (1, 1)),
    'East': ((X1, YC), math.pi / 2, YB - YF - 2 * WT - .02, [(WIN_E[0] - YC, WIN_E[1], WIN_E[2], WIN_E[3], 'window')], (0, 0)),
    'West': ((X0, YC), -math.pi / 2, YB - YF - 2 * WT - .02, [(-(DOOR_Y - YC), DOOR_W, PL, DOOR_H, 'door')], (0, 0)),
}


def wframe(name):
    (wx, wy), a, L, ops, posts = WALLS[name]
    return T(wx, wy, 0) @ RZ(a), L, ops, posts


def lattice_window(P, R, name, cx, sill, w, h):
    """A lattice window (格窗): heavy frame, a square grid of thin bars over paper, a board panel under a transom at the foot."""
    zc = sill + h / 2
    for x in (cx - w / 2 - .04, cx + w / 2 + .04):
        box(name + '_Jamb', (x, -.03, zc), (.09, .16, h + .1), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
    box(name + '_Sill', (cx, -.05, sill - .035), (w + .24, .2, .08), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    zp = sill + h * .24                                 # transom over the bottom panel
    box(name + '_Transom', (cx, -.025, zp), (w, .07, .05), P['timber'], bevel=.006, seg=1, group='Wood', grain='x')
    box(name + '_Panel', (cx, .0, (sill + zp) / 2), (w, .03, zp - sill), P['door'], bevel=.004, seg=1, group='Wood', grain='x', uvw=.8)
    box(name + '_Mullion', (cx, -.025, (zp + sill + h) / 2), (.05, .07, sill + h - zp), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
    g = .115; nx = max(3, int(round(w / 2 / g))); nz = max(3, int(round((sill + h - zp) / g)))
    for half in (-1, 1):
        x0 = cx + (half - 1) * w / 4 + .0; ww = w / 2
        for j in range(1, nx):
            box(name + '_Bar', (cx + half * w / 4 - ww / 2 + j * ww / nx, -.02, (zp + sill + h) / 2), (.022, .035, sill + h - zp), P['timber'], bevel=0., group='Wood', grain='z', detail=1)
        for j in range(1, nz):
            box(name + '_Bar_Rail', (cx + half * w / 4, -.02, zp + j * (sill + h - zp) / nz), (ww, .035, .022), P['timber'], bevel=0., group='Wood', grain='x', detail=1)
    sheet(name + '_Paper', 6, 6, lambda u, v: (cx - w / 2 + w * u, .02, zp + (sill + h - zp) * v), P['paper'], solid=.003, grain='x')
    box(name + '_Head', (cx, -.03, sill + h + .04), (w + .2, .16, .08), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')


def door1(P, R, cx, w, head):
    """Single plank leaf, shut, in a heavy frame with a stone threshold; an iron ring pull."""
    for x in (cx - w / 2 - .055, cx + w / 2 + .055):
        box('Door_Jamb', (x, -.02, (PL - .01 + head) / 2), (.12, .2, head - PL + .01), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
    rbox('Door_Threshold', (cx, .05, PL + .03), (w + .14, .22, .06), P['stone'][1], r=.01, amp=.002, freq=3., hew=0, seed=7, div=.25, flat='zZ', group='Stone')
    hh = head - PL - .08
    vw.plank_leaf('Door_Leaf', cx, .1, PL + .06, w - .01, hh, .05, P['door'], R, battens=(PL + .45, head - .45), nails=P['iron'], uvw=1.4)
    zr = 1.2 + PL * .5; x = cx - w / 2 + .14
    cyl('Door_Ring_Plate', (x, .07, zr), .036, .01, P['iron'], axis='y', verts=12, bevel=.002)
    torus('Door_Ring', (x, .058, zr - .038), .046, .0065, P['iron'], rot=(math.pi / 2, 0, 0), major=16, minor=6)


def door_hood(P, R, cx, head, W=1.5, dep=.66):
    """In a wall's local frame (face at y = 0, out -y): a small tiled hood on two short beams, each held by a diagonal brace."""
    z_wall, z_out = head + .55, head + .3
    slope = math.atan2(z_wall - z_out, dep)
    for dx in (-W / 2 + .14, W / 2 - .14):
        x = cx + dx; zb = z_out - .09
        box('Hood_Beam', (x, -dep / 2 - .02, (z_wall + z_out) / 2 - .1), (.09, dep + .12, .11), P['timber'], bevel=.008, seg=2, rot=(slope, 0, 0), group='Wood', grain='y')
        along('Hood_Brace', (x, -.02, zb - .6), (x, -dep + .15, zb - .05), .042, P['timber'], verts=6, group='Wood', grain='z')
        box('Hood_Brace_Pad', (x, -.03, zb - .64), (.11, .06, .16), P['timber'], bevel=.006, seg=1, group='Wood', grain='z', detail=1)
    box('Hood_Ledger', (cx, -.05, z_wall - .1), (W, .1, .12), P['timber'], bevel=.008, seg=2, group='Wood', grain='x')
    L = math.hypot(dep, z_wall - z_out)
    box('Hood_Boards', (cx, -dep / 2, (z_wall + z_out) / 2 - .015), (W + .06, L, .03), P['boards'], bevel=.004, seg=1, rot=(slope, 0, 0), group='Wood', grain='y')
    box('Hood_Fascia', (cx, -dep + .015, z_out - .06), (W + .06, .03, .1), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
    QR.mono_tiles(P, 'Hood', (cx, -dep, z_out), (0., -math.cos(slope), -math.sin(slope)), (1., 0., 0.), L - .02, W + .04,
                  cell=lambda kind, k, r: (2 if r < .35 else 0 if r < .7 else 1) + (4 if kind == 'roll' else 0))


def climber(P, R, x_base, x_lo, x_hi, top):
    """In a wall's local frame: a woody climber from the foot at x_base, four stems up the face between x_lo and x_hi, leaves and
    clusters of pink-white flowers."""
    stems = []
    for k in range(4):
        pts = [Vector((x_base + R.uniform(-.08, .08), -.05, .03))]
        x = pts[0].x
        for j in range(1, 10):
            z = .03 + j * (top - .1) / 9
            x += R.uniform(-.12, .12) + (.035 if k % 2 else -.035)
            x = min(x_hi, max(x_lo, x))
            pts.append(Vector((x, -.05 - .015 * math.sin(j + k), z)))
        if k >= 2:   # two stems run along under the eave
            for j in range(3):
                pts.append(pts[-1] + Vector(((-.22 if k == 2 else .15) * (j + 1) * .5, 0., .02)))
        stems.append(pts)
        tube('Climber_Stem', [tuple(p) for p in pts], .013 - .002 * k, P['vine_stem'], res=5, uvw=.4)
    leafs = []
    for pts in stems:
        for j in range(1, len(pts) - 1):
            for _ in range(R.randint(6, 9)):
                leafs.append(pts[j].lerp(pts[j + 1], R.random()) + Vector((R.uniform(-.11, .11), -R.uniform(.0, .07), R.uniform(-.07, .07))))
    V, F = [], []
    for p in leafs:
        a = R.uniform(0, 6.28); s = R.uniform(.05, .08)
        u = Vector((math.cos(a), 0., math.sin(a))) * s; v = Vector((-math.sin(a) * .6, -.35, math.cos(a) * .6)) * s
        b = len(V); V += [tuple(p - u * .1), tuple(p + v), tuple(p + u), tuple(p - v)]
        F.append((b, b + 1, b + 2, b + 3))
    mesh('Climber_Leaves', V, F, P['vine_leaf'], group='Main', detail=1, grain='x', solid=.002, uvw=.4)
    V, F = [], []
    for k in range(150):
        pts = stems[R.randrange(len(stems))]; j = R.randrange(2, len(pts) - 1)
        c = pts[j].lerp(pts[min(j + 1, len(pts) - 1)], R.random()) + Vector((R.uniform(-.1, .1), -.06, R.uniform(-.08, .08)))
        for q in range(R.randint(2, 4)):
            p = c + Vector((R.uniform(-.04, .04), -.01, R.uniform(-.04, .04))); r = R.uniform(.02, .03); b = len(V)
            for s in range(5):
                a = s * math.tau / 5
                V.append((p.x + r * math.cos(a), p.y - .004 * (s % 2), p.z + r * math.sin(a)))
            V.append((p.x, p.y - .006, p.z))
            for s in range(5):
                F.append((b + 5, b + s, b + (s + 1) % 5))
    mesh('Climber_Flowers', V, F, P['flower'], group='Main', detail=1, grain='x', solid=.002, uvw=.3)


FOOT_TOP = .92                          # mean top of the rubble foot
def foot_proud(z): return .115 - .085 * min(1., max(0., z) / FOOT_TOP)     # it leans back into the wall


def rubble_foot(P, R, wname, ops, long_wall):
    """Field stones from the ground to about 0.9 m, the plaster peeled off above them in a ragged line and up the corners."""
    M, L, _, _ = wframe(wname)
    full = (X1 - X0) if long_wall else (YB - YF)
    xa, xb = -full / 2 + .1, full / 2 - .1          # the corners are quoins()
    doors = [(cx - w / 2 - .12, cx + w / 2 + .12) for cx, w, sill, head, kind in ops if kind == 'door']
    ph = R.uniform(0, 6.28)
    def keep(x, z):
        if z < FOOT_TOP - .1: return True
        if any(abs(x - cx) < w / 2 + .3 and z > sill - .2 for cx, w, sill, head, kind in ops): return False
        return z < FOOT_TOP + .05 * math.sin(x * 2.3 + ph)
    spans = [(xa, xb, 1.12)]
    for a, b in doors:
        spans = [(xa, a, 1.12), (a, b, None), (b, xb, 1.12)]
    for a, b, top in spans:
        if top is None:
            QB.bed(f'Foot_Bed_{wname}', a, b, 0., PL - .015, P['mortar'], foot_proud)
            QB.panel(f'Foot_Stone_{wname}', R, a, b, 0., PL, P['wall_stone'], foot_proud, size=(.4, .17))
        else:
            QB.bed(f'Foot_Bed_{wname}', a - (.1 if a == xa else 0.), b + (.1 if b == xb else 0.), 0., FOOT_TOP - .1, P['mortar'], foot_proud)
            QB.panel(f'Foot_Stone_{wname}', R, a, b, 0., top, P['wall_stone'], foot_proud, keep=keep)


def quoins(P, R):
    """Corner stones laid turn about, long side along one wall then the other, from the ground to above the rubble, the top ones in the
    peeled plaster."""
    k = 0
    for cx, sx in ((X0, -1), (X1, 1)):
        for cy, sy in ((YF, -1), (YB, 1)):
            z = 0.; top = R.uniform(1.25, 1.75); turn = R.randrange(2)
            while z < top:
                h = R.uniform(.16, .24); a, b = R.uniform(.36, .5), R.uniform(.22, .3)
                if z > FOOT_TOP: a *= .85; b *= .8
                lx, ly = (a, b) if turn else (b, a)
                o = foot_proud(z + h / 2) + R.uniform(.02, .035)
                rbox('Corner_Quoin', (cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h - .012), R.choice(P['wall_stone']),
                     r=.065, amp=.018, freq=2.4, hew=1, chips=2, seed=900 + k, div=.2, group='Stone')
                k += 1; z += h; turn = 1 - turn


def walls(P, R):
    quoins(P, R)
    for wname in WALLS:
        M, L, ops, posts = wframe(wname)
        long_wall = any(posts)
        with xf(M):
            slab(f'Wall_{wname}', L - .02 if long_wall else YB - YF - .004, ops, PL - .02, WTOP - (.14 if long_wall else 0.), .0, WT, P['plaster'], P['plaster_in'])
            box(f'Wall_Plate_{wname}', (0., .1 if long_wall else .17, WTOP - .07), (L + (.14 if long_wall else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            rubble_foot(P, R, wname, ops, long_wall)
            for cx, w, sill, head, kind in ops:
                if kind == 'window':
                    lattice_window(P, R, f'Window_{wname}_{cx:+.1f}', cx, sill, w, head - sill)
                else:
                    box(f'Lintel_{wname}', (cx, -.03, head + .06), (w + .34, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                    door1(P, R, cx, w, head)
                    door_hood(P, R, cx, head)
            if long_wall:           # short bracket posts under the plate at the corners (cand-1), not full-height posts
                for end in (-1, 1):
                    box(f'Corner_Bracket_{wname}', (end * (L / 2 - .12), -.06, WTOP - .27), (.15, .16, .3), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
                    box(f'Corner_Bracket_Foot_{wname}', (end * (L / 2 - .12), -.045, WTOP - .45), (.11, .1, .1), P['timber'], bevel=.02, seg=2, group='Wood', grain='z')
            if wname == 'West':     # the climber right of the door, as H1 sees it (towards the front corner)
                climber(P, R, L / 2 - .25, -(DOOR_Y - YC) + DOOR_W / 2 + .3, L / 2 + .2, WTOP - .1)


def infill(P, name, p0, p1, z0, mat, n=16, inset=.08, t=.1, top=None):
    (ax, ay), (bx, by) = p0, p1
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L; nx, ny = uy, -ux
    top = top or under_world
    V, F = [], []
    for q in range(n + 1):
        x, y = ax + (bx - ax) * q / n, ay + (by - ay) * q / n
        zt = top(x, y) + .005
        for s in (inset - t / 2, inset + t / 2):
            V.append((x - nx * s, y - ny * s, z0 - .01)); V.append((x - nx * s, y - ny * s, max(zt, z0 + .02)))
    for q in range(n):
        a = q * 4; b = a + 4
        F += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a + 1, b + 1, b + 3, a + 3), (a, a + 2, b + 2, b)]
    F += [(0, 1, 3, 2), (n * 4, n * 4 + 2, n * 4 + 3, n * 4 + 1)]
    o = mesh(name, V, F, mat, group='Wood' if mat is P['timber'] else 'Main', grain='x', uvw=.5)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o


def roof_fill(P):
    infill(P, 'Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), WTOP, P['timber'], n=24)
    infill(P, 'Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), WTOP, P['timber'], n=24)
    infill(P, 'Gable_East', (X1, YF), (X1, YB), WTOP + .0098, P['plaster'], n=24, t=.16, inset=.08)
    infill(P, 'Gable_West', (X0, YB), (X0, YF), WTOP + .0098, P['plaster'], n=24, t=.16, inset=.08)
    # purlin ends through the gables (cand-1): the ridge purlin and one under each slope
    for x, sx in ((X1, 1), (X0, -1)):
        for y in (YC, YC - .95, YC + .95):
            zk = under_world(x, y) - .2
            box('Purlin_End', (x + sx * .09, y, zk), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
    for x in (X1 + .06, X0 - .06):
        RF.sweep_box('Gable_Rake', [(x, y, under_world(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def footing(P, R):
    box('Footing_Core', (XC, YC, PL / 2 - .02), (X1 - X0 - .06, YB - YF - .06, PL - .04), P['mortar'], bevel=0., uvw=.12)
    rbox('Door_Step', (X0 - .32, DOOR_Y, PL / 4), (.46, 1.15, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=330, div=.25,
         flat='zZ', group='Stone')


# ------------------------------------------------------------------ back lean-to shed (E1 / E2 / E3)
def shed_z(y):
    return SH_TOP + (SH_LOW - SH_TOP) * (y - YB) / (SH_EAVE - YB)


def shed(P, R):
    slope = math.atan2(SH_TOP - SH_LOW, SH_EAVE - YB)
    under = lambda y: shed_z(y) - .035
    xx0, xx1 = X0 - .3, X1 + .3
    box('Shed_Floor', ((X0 + X1) / 2, (YB + .03 + SB + .12) / 2, .05), (X1 - X0 + .3, SB + .12 - YB - .03, .1), P['shed_earth'], bevel=.01, seg=1, uvw=.3)
    for x in SXP:
        rbox('Shed_Post_Pad', (x, SB, .07), (.26, .26, .14), P['stone'][1], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=int(x * 10) + 500, div=.25, flat='zZ', group='Stone')
        box('Shed_Post', (x, SB, (.14 + under(SB) - .16) / 2), (.13, .13, under(SB) - .16 - .14), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
    box('Shed_Beam', ((xx0 + xx1) / 2, SB, under(SB) - .08), (xx1 - xx0 - .2, .15, .15), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    box('Shed_Ledger', ((X0 + X1) / 2, YB + .075, under(YB + .075) - .08), (X1 - X0 + .2, .15, .15), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    for i, x in enumerate(SXP):   # knee braces from the posts to the beam, and tie beams back to the wall
        if 0 < i < len(SXP) - 1: continue
        s = 1 if i == 0 else -1
        along('Shed_Brace', (x, SB, under(SB) - .62), (x + s * .45, SB, under(SB) - .12), .035, P['timber'], verts=6, group='Wood', grain='z', detail=1)
    for x in SXP:
        box('Shed_Tie', (x, (YB + SB) / 2, under(SB) - .22), (.1, SB - YB, .1), P['timber'], bevel=.008, seg=1, group='Wood', grain='y')
    L = (SH_EAVE - YB + .05) / math.cos(slope); ym = (YB + SH_EAVE) / 2
    for x in [xx0 + .12 + (xx1 - xx0 - .24) * i / 6 for i in range(7)]:
        box('Shed_Rafter', (x, ym, shed_z(ym) - .085), (.08, L, .1), P['timber'], bevel=.008, seg=2, rot=(-slope, 0, 0), group='Wood', grain='y')
    box('Shed_Boards', ((xx0 + xx1) / 2, ym, shed_z(ym) - .02), (xx1 - xx0, L, .03), P['boards'], bevel=.004, seg=1, rot=(-slope, 0, 0), group='Wood', grain='y')
    box('Shed_Fascia', ((xx0 + xx1) / 2, SH_EAVE - .02, SH_LOW - .07), (xx1 - xx0, .03, .12), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
    QR.mono_tiles(P, 'Shed', ((xx0 + xx1) / 2, SH_EAVE, SH_LOW), (0., math.cos(slope), -math.sin(slope)), (1., 0., 0.), L - .02, xx1 - xx0,
                  cell=lambda kind, k, r: (2 if (r < .3 and k < 2) or r < .08 else 0 if r < .7 else 1) + (4 if kind == 'roll' else 0))
    # herbs: two bamboo bars across the shed under the ties, bundles hung all along (E3)
    for yb, nb in ((YB + .55, 12), (SB - .3, 11)):
        hz = under(yb) - .34
        along('Herb_Bar', (xx0 + .4, yb, hz), (xx1 - .7, yb, hz), .022, P['pole'], verts=8, group='Main', grain='x')
        for i in range(nb):
            x = xx0 + .65 + (xx1 - xx0 - 1.6) * i / (nb - 1) + R.uniform(-.06, .06)
            herb_bundle(P, f'Shed_Herb', (x, yb + R.uniform(-.02, .02), hz - .01), R.uniform(.5, .66), P['herb_green'], R, w=.22,
                        head=P['herb_purple'] if (i % 4 == 2 and yb > 2.) else None)
    # a table at the west end with a teapot, two bowls and jars; jars and baskets along the floor (E1)
    tx, ty = X0 + .55, (YB + SB) / 2 + .1
    box('Table_Top', (tx, ty, .78), (.95, .55, .045), P['plank'], bevel=.006, seg=2, group='Wood', grain='x')
    for dx in (-.4, .4):
        for dy in (-.22, .22):
            box('Table_Leg', (tx + dx, ty + dy, .45), (.05, .05, .67), P['plank'], bevel=.005, seg=1, group='Wood', grain='z')
    box('Table_Stretcher', (tx, ty, .3), (.8, .04, .04), P['plank'], bevel=.004, seg=1, group='Wood', grain='x', detail=1)
    teapot(P, (tx - .2, ty, .805))
    for k, dx in enumerate((.1, .27)):
        lathe(f'Bowl_{k}', [(0., 0.), (.03, 0.), (.035, .006), (.07, .045), (.065, .048), (.03, .012), (0., .012)], (tx + dx, ty + .05, .805), P['clay'], seg=20, uvw=1.5, detail=1)
    clay_jar(P, 'Shed_Jar_0', (tx + .1, ty - .05, .1), .42, lid=True, seed=1.3)
    clay_jar(P, 'Shed_Jar_1', (X0 - .45, SB - .35, 0.), .8, lid=True, seed=2.1)
    clay_jar(P, 'Shed_Jar_2', (X0 + .55, SB - .0, 0.), .55, lid=False, seed=.7)
    bamboo_basket(P, 'Shed_Basket_0', (X0 + 1.2, SB - .03, 0.), s=1.05)
    bamboo_basket(P, 'Shed_Basket_1', (X1 - .6, YB + .5, .1), s=.85)
    with xf(T(WIN_B[0] + 1.25, YB + .06, .9) @ RZ(math.pi)):
        bamboo_tray(P, (0., 0., 0.), R=.34, tilt=math.radians(82))


def teapot(P, p):
    x, y, z = p
    lathe('Teapot', [(0., 0.), (.055, 0.), (.075, .02), (.085, .06), (.075, .1), (.045, .118), (.038, .125), (0., .125)], (x, y, z), P['iron_pot'], seg=24, uvw=1.5)
    lathe('Teapot_Lid', [(0., 0.), (.04, 0.), (.036, .012), (.012, .02), (.014, .034), (0., .036)], (x, y, z + .12), P['iron_pot'], seg=16, uvw=1.5, detail=1)
    tube('Teapot_Spout', [(x + .07, y, z + .05), (x + .11, y, z + .08), (x + .135, y, z + .115)], .012, P['iron_pot'], radii=[.016, .011, .008], res=8, detail=1)
    tube('Teapot_Handle', [(x - .05, y, z + .12), (x - .02, y, z + .19), (x + .03, y, z + .19), (x + .055, y, z + .115)], .006, P['iron_pot'], res=6, detail=1)


def herb_bundle(P, name, top, L, mat, R, w=.16, head=None):
    """Game-weight bundle: cord and tie, a few bare stems, three overlapping lobed leafy masses (narrow at the tie, widest low)."""
    x, y, z = top
    along(name + '_Cord', (x, y, z), (x, y, z - .07), .004, P['twine'], verts=4, group='Main', detail=1)
    torus(name + '_Tie', (x, y, z - .09), .018, .006, P['twine'], major=10, minor=4, group='Main', detail=1)
    for k in range(4):
        a = k * 2.4 + R.uniform(0, .5); r_ = R.uniform(.6, 1.) * w * .45
        along(name + '_Stem', (x, y, z - .05), (x + math.cos(a) * r_ * .7, y + math.sin(a) * r_ * .5, z - .09 - L * R.uniform(.85, 1.05)), .004, P['herb_stem'], verts=4, group='Main', detail=1)
    # a lean core, then long drooping leaves from the tie to the foot: gathered at the top, spreading below, ragged at the end
    wid = lambda t: w * .5 * (.14 + .86 * min(1., t * 1.35) ** .8) * (1. if t < .8 else 1. - (t - .8) * .9)
    lathe(name + '_Mass', [(0., 0.)] + [(wid(t) * .62, -L * t) for t in (.08, .35, .65, .88)] + [(0., -L * .95)], (x, y, z - .1), mat, seg=6, uvw=.6, detail=1)
    for part, m_ in (('A', mat), ('B', head or mat)):
        V, F = [], []
        for q in range(20):
            t = (q + R.random()) / 20 * .86; a = q * 2.39996 + (0. if part == 'A' else 1.2); rad = wid(t) * R.uniform(.55, .95)
            p = Vector((x + math.cos(a) * rad, y + math.sin(a) * rad * .8, z - .1 - L * t))
            out = Vector((math.cos(a), math.sin(a) * .8, 0.)); ln = R.uniform(.085, .15)
            u = (out * R.uniform(.3, .75) + Vector((0., 0., -1.))).normalized() * ln; v = Vector((-math.sin(a), math.cos(a), 0.)) * ln * R.uniform(.16, .26)
            b = len(V); V += [tuple(p), tuple(p + u * .45 + v + out * .008), tuple(p + u), tuple(p + u * .45 - v + out * .008)]
            F.append((b, b + 1, b + 2, b + 3))
        mesh(name + '_Leaves_' + part, V, F, m_, group='Main', detail=1, grain='z', solid=.002, uvw=.5)


# ------------------------------------------------------------------ east stall (P4): canvas awning on bamboo, a herb rack, baskets, jars
def stall(P, R):
    y0, y1 = ST_Y; xw = X1 + .02
    for y in (y0 + .08, y1 - .08):
        along('Awning_Pole', (ST_X + .06, y + R.uniform(-.02, .02), 0.), (ST_X, y, ST_Z1 + .12), .028, P['pole'], verts=8, group='Main', grain='z')
        rope('Awning_Lash', [(ST_X - .03, y - .03, ST_Z1 - .01), (ST_X + .03, y + .03, ST_Z1 + .02), (ST_X + .03, y - .03, ST_Z1 + .04)], .006, P['twine'], ply=2, seg=6, detail=1)
    along('Awning_Bar', (ST_X, y0 - .05, ST_Z1), (ST_X, y1 + .05, ST_Z1), .022, P['pole'], verts=8, group='Main', grain='y')
    box('Awning_Batten', (xw + .03, (y0 + y1) / 2, ST_Z0 + .02), (.05, y1 - y0 + .1, .07), P['timber'], bevel=.005, seg=1, group='Wood', grain='y')
    ph = [R.uniform(0, 6.28) for _ in range(5)]
    def surf(u, v):
        y = y0 + (y1 - y0) * u
        x = xw + .06 + (ST_X - xw - .06) * v
        z = ST_Z0 + (ST_Z1 + .03 - ST_Z0) * v - math.sin(math.pi * v) * (.06 + .04 * math.sin(math.pi * u))
        z += .01 * math.sin(u * 13 + ph[0]) * math.sin(v * 4 + ph[1])
        return (x, y, z)
    sheet('Awning_Canvas', 28, 10, surf, P['canvas'], solid=.004, grain='y')
    def flap(u, v):
        y = y0 - .02 + (y1 - y0 + .04) * u
        h = .2 + .03 * math.sin(u * 17 + ph[2]) + .02 * math.sin(u * 41 + ph[3])
        return (ST_X + .03 + .01 * v, y, ST_Z1 + .03 - h * v)
    sheet('Awning_Flap', 28, 3, flap, P['canvas'], solid=.003, keep=lambda u, v: not (v > .7 and math.sin(u * 53 + ph[4]) > .6), grain='y')
    # drying rack against the gable: two bamboo uprights, two bars, herbs green and purple
    rx = X1 + .4; rz = 1.72
    for y in (y0 + .3, y1 - .3):
        along('Rack_Post', (rx, y, 0.), (rx, y, rz + .1), .022, P['pole'], verts=8, group='Main', grain='z')
    along('Rack_Bar', (rx, y0 + .2, rz), (rx, y1 - .2, rz), .018, P['pole'], verts=8, group='Main', grain='y')
    along('Rack_Bar_Low', (rx, y0 + .25, 1.15), (rx, y1 - .25, 1.15), .015, P['pole'], verts=8, group='Main', grain='y', detail=1)
    n = 10
    for i in range(n):
        y = y0 + .5 + (y1 - y0 - 1.) * i / (n - 1) + R.uniform(-.03, .03)
        herb_bundle(P, f'Rack_Herb', (rx, y, rz - .01), R.uniform(.4, .52), P['herb_green'], R, w=.16, head=P['herb_purple'] if i >= 6 else None)
    bamboo_basket(P, 'Stall_Basket_0', (rx + .25, y0 + .45, 0.), s=1.1)
    bamboo_basket(P, 'Stall_Basket_1', (rx + .35, y0 + .95, 0.), s=.75)
    clay_jar(P, 'Stall_Jar_0', (rx + .3, y1 - .55, 0.), .85, lid=True, seed=.3)
    clay_jar(P, 'Stall_Jar_1', (rx + .2, y1 - .15, 0.), .55, lid=False, seed=1.7)
    with xf(T(X1 + .1, y0 + 1.45, .4) @ RZ(-math.pi / 2)):
        bamboo_tray(P, (0., 0., 0.), R=.34, tilt=math.radians(80))


def growth(P, R):
    for _ in range(40):
        side = R.random()
        if side < .35: x, y = R.uniform(X0, X1), YF - .3
        elif side < .55: x, y = X0 - .28, R.uniform(YF, YB)
        elif side < .75: x, y = X1 + .28, R.uniform(YF, YB)
        else: x, y = R.uniform(X0, X1), SB + .12
        if x < X0 and abs(y - DOOR_Y) < .7: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


# ------------------------------------------------------------------ collision
def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .15, X1 + .15, YF - .15, YB + .15, 0., WTOP)                    # the house on its footing, door shut
    prism(X0 - .55, X0 - .15, DOOR_Y - .58, DOOR_Y + .58, 0., PL / 2)          # door step
    for x in SXP:
        prism(x - .13, x + .13, SB - .13, SB + .13, 0., SH_LOW)                # shed posts (the shed is open: walk in)
    prism(X0 + .05, X0 + 1.05, (YB + SB) / 2 - .25, (YB + SB) / 2 + .45, 0., .82)                 # table
    prism(X0 - .8, X0 + 1.5, SB - .7, 2.98, 0., .7)                             # jars and basket at the shed's west end
    prism(X1 + .15, X1 + .8, ST_Y[0] + .1, ST_Y[1] - .1, 0., 1.)              # rack, baskets, jars
    for y in (ST_Y[0] + .08, ST_Y[1] - .08):
        prism(ST_X - .05, ST_X + .12, y - .05, y + .05, 0., ST_Z1)             # awning poles
    return V, F


# ------------------------------------------------------------------ build
def build_h08(P):
    R = random.Random('H08')
    VR.configure(**ROOF)
    footing(P, R); walls(P, R); roof_fill(P)
    def cell(kind, side, x, k, r):          # old roof: dark firings, lichen low on both slopes and near the gables, more on the back
        patch = math.sin(x * 1.9 + side) * math.sin(k * .8 + x * .7 + side * 2.) + .5 * math.sin(x * 4.3 + k * 1.7)       # moss grows in drifts
        base = 2 if patch > .55 + r * .5 or (k < 2 and r < .2) else 3 if r > .88 else 1 if r < .36 else 0
        return base + (4 if kind == 'roll' else 0)
    with xf(T(XC, YC, 0.)):
        QR.build(P, R, cell=cell)
    shed(P, R); stall(P, R); growth(P, R)
    socket('Socket_Door', (X0 - .15, DOOR_Y, PL), rot=(0, 0, math.pi / 2))
    socket('Socket_Shed', ((X0 + X1) / 2, (YB + SB) / 2, .1))
    socket('Socket_Stall', ((X1 + ST_X) / 2, (ST_Y[0] + ST_Y[1]) / 2, 0.))
    S['collision_mesh'] = collision()
    S['prop'] = dict(kind='qxhouse')
    __import__('vl_house').occluded_uvw()


NOTE_H08 = ('青溪村 H08 巷1（工作包 2026-12-01 A 批樣品）：8 × 6 m 地塊，一層，正面（落點圖紅邊）朝巷子。主屋 5.2 × 3.04 m，牆腳是疊砌圓角石（高約 0.9 m）、四角疊轉角石，屋脊順長邊。'
            '各面依設計圖相機實際看到的那一面配置：西山牆（H1）＝單扇木板門、門上小瓦披簷由兩根斜撐托著、門右一株開粉白花的爬藤；'
            '背面（E1、E2、E3）＝整排單坡開敞木棚（五根柱、斜撐、瓦頂），兩根竹竿吊滿綠草藥（幾束紫花），西端小桌上鐵茶壺、陶碗，地上罈罐、竹簍，牆上格窗；'
            '東山牆（P4）＝米色舊布篷搭在竹竿上，下面竹曬架吊綠色和紫色草藥束，地上竹簍、竹匾、陶罐，篷上一扇小窗；正面（T2）＝兩扇格窗。'
            '屋頂接合（qx_roof.py）：椽子收在封簷板後、板瓦口下有滴水、筒瓦口有瓦當、山牆邊鋪封邊瓦、屋脊為灰漿座＋三層疊瓦＋筒瓦蓋、兩端疊瓦微起；'
            '黛黑瓦（QX_Shared 共用貼圖），門披簷與後棚用同一套瓦。'
            '碰撞：主屋連石基（門關著）、門前踏石、棚柱、小桌、罈罐、曬架、布篷竹竿；後棚和東側篷下可以走進去。')


def register(ASSETS):
    common = dict(kind='qxhouse', cond='elderly', tex=2048, tex_atlas={'Main': 4096, 'Wood': 4096}, ver='v001', slot='A1_QingxiVillage_House', minTier='standard', clamp_max=.035, uv_shape='CONVEX',
                  atlases={'Main': ['Main', 'Detail_Small'], 'Stone': ['Stone'], 'Wood': ['Wood']}, hidden_uvw_scale=.25,
                  origin='centre of the lot at ground level, front (the placement plan\'s red edge) -Y',
                  method='procedural mesh construction (art/source/village-houses-b/qx_house.py, qx_roof.py on vh_roof.py; walls and props from vh_court.py); '
                         'procedural shaders baked to three atlases (Main 4096, Stone 2048, Wood 4096); roof tiles on the shared 1024 QX tile texture (QX_Shared)',
                  based_on='new house (work pack 2026-12-01 A1 16 houses); materials, walls and props shared with VL01-05 and VH01-05')
    ASSETS['H08_Lane1'] = dict(common, ver='v002', zh='青溪民居 H08 巷1', palette=palette, build=build_h08, limit=(8., 6., 6.), box=((-4., -3., 0.), (4., 3., 6.)),
                               ref='H08/H08-cand-1', reference='art/references/H08/ (AI three-view H08-cand-1, Codex image_gen, chosen of three; proportions from the work pack\'s written sizes, not measured from the image)',
                               slot_xy=(18.17, -37.25), rot_z_deg=122.7, note=NOTE_H08)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, 12.), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, YC) for x in (X0 + .5, XC, X1 - .5)]
    eaves = [down(XC, y) for y in (YF - .6, YB + .5)]
    check('ridge_along_front', all(ridge) and all(eaves) and min(ridge) > max(eaves) + 1.,
          {'ridge_top_m': ridge, 'roof_near_eaves_m': eaves})
    tiles_near = down(XC, YC - .5)
    check('ridge_raised_over_tiles', ridge[1] and tiles_near and ridge[1] - tiles_near > .45, {'ridge_m': ridge[1], 'tiles_0_5m_down_m': tiles_near})
    ef = hit((XC, -12., WTOP - .2), (0, 1, 0), 1)
    check('front_eave_overhang_about_1m', ef is not None and .92 < YF - ef < 1.1, {'front_eave_y_m': ef, 'front_wall_y_m': YF})
    at_door = hit((-12., DOOR_Y, 1.2), (1, 0, 0), 0); beside = hit((-12., DOOR_Y + 1.1, 1.6), (1, 0, 0), 0)
    hood = (lambda h: round(h[0].z, 3) if h else None)(body((X0 - .4, DOOR_Y, DOOR_H + 1.1), (0, 0, -1)))   # cast from under the main roof's gable overhang
    check('west_door_with_hood', at_door is not None and beside is not None and at_door > beside + .05 and hood and DOOR_H + .25 < hood < DOOR_H + .9,
          {'door_hit_x_m': at_door, 'wall_hit_x_m': beside, 'hood_top_m': hood})
    sh = [down(XC, y) for y in (YB + .4, SB)]
    check('back_shed_lower_open', all(sh) and sh[0] > sh[1] and hit((XC + .2, 12., 1.2), (0, -1, 0), 1) is not None and hit((XC + .2, 12., 1.2), (0, -1, 0), 1) < YB + .6,
          {'shed_roof_m': sh})
    return {'ridge_m': ridge, 'eaves_m': eaves, 'shed_roof_m': sh}
