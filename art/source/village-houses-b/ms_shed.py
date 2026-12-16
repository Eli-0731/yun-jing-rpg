"""MS02 timber market shed (work pack 2026-11-28 B-150h, batch B; 3.5 x 2.5 m, three pieces).

Concept: docs/execution/2026-11-28/images/A1_concept_1_overview.png (the sheds round the plaza under the big tree: open timber sheds with
a dark plank or tiled roof) and A1_concept_2_entry.png (right: a shop front with plank shelves and a counter of goods under the eave).
Four square posts on stone pads carry a front and a back beam (side ties lower down, knee braces at the front); a plank back wall nailed
to rails; open shelves and a drawer cabinet against the back wall; a plank counter along the front with a gap at one end for the
stallholder to come in by. Roof: A and C a single slope of weathered boards with battens over the joints, high at the front and shedding
rain to the back; B a small two-slope roof of the VL pan-and-roll tiles (黛瓦) on a king-post frame.
A: plank roof, cabinet on the right. B: tile roof, cabinet on the left. C: plank roof, older: a half-height plank wall on the left side,
three newer boards in the roof, one drawer pulled out, a rolled bamboo blind under the front beam.
The goods are other pieces (ST01, BK01, YP08): here only sockets mark where they go.
Origin: centre of the footprint at ground level, front (the customers' side) -Y. Footprint (the roof) 3.5 x 2.5 m.
"""
import math, random
import vl_mats
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
import mk_mats as mm
import fr_parts as FP
from cr_parts import rbox, rope
import bmesh
from ti_core import S, box, cyl, torus, socket, mesh, xf, T, RZ
from vh_court import along

VARIANTS = {
    'A': dict(roof='plank', cab=1, seed='MS02A'),
    'B': dict(roof='tile', cab=-1, seed='MS02B'),
    'C': dict(roof='plank', cab=1, worn=True, side_wall=True, blind=True, seed='MS02C'),
}
VAR = VARIANTS['A']
PX, PY = 1.42, .92          # post centre lines
POST = .12
BEAM_W, BEAM_H = .12, .14
ZF, ZB = 2.42, 2.14         # plank roof: tops of the front and back beams (one slope, high at the front)
RAF_H = .09
BT = .025                   # roof board thickness
RX0, RX1, RY0, RY1 = -1.75, 1.75, -1.24, 1.225     # the roof's extent
TILE_ROOF = dict(z0=2.3, rise=.5, depth_front=1.235, depth_back=1.215, xh=1.43, lift_eave=.08, lift_end=.04)
WALL_T = .025
COUNTER_H = .9
YC0, YC1 = -.8, -.3         # the counter's front and back faces
CAB_W, CAB_D, CAB_H = 1.0, .42, 1.15
ROWS, COLS = 5, 4


def palette(v='A'):
    P = vl_mats.palette('diligent')
    vw.apply(P, 'diligent')
    V = VARIANTS[v]
    if V['roof'] == 'tile': P['roof'] = RF.roof_material()
    # roof boards: long out in the weather, grey on top (concept 1: the plank roofs read dark grey-brown)
    P['roof_board'] = vw.old_wood('Shed_Roof_Board', (.035, .03, .025), (.115, .098, .078), weather=(.15, .145, .132), grey=.7, ground_h=0., period=.05, checks=1.4)
    P['new_board'] = vw.old_wood('Shed_New_Board', (.07, .05, .032), (.2, .145, .095), weather=(.17, .155, .13), grey=.25, ground_h=0., period=.045)
    P['cabinet'] = vw.old_wood('Drawer_Cabinet', (.04, .025, .016), (.13, .085, .052), weather=(.12, .105, .088), grey=.22, ground_h=.05, period=.035, sheen=.1)
    P['iron'] = mm.cast_iron('Pull_Iron')
    P['twine'] = mm.hemp('Shed_Hemp', (.2, .15, .08), twist=200.0)
    if V.get('blind'):
        P['blind'] = mm.bamboo('Blind_Bamboo', green=(.09, .08, .05), straw=(.26, .2, .12))
    return P


# ------------------------------------------------------------------ helpers
def zr(y):
    """Plank roof: top of the rafters (underside of the boards) at y."""
    return ZF + (y + PY) * (ZB - ZF) / (2 * PY) + RAF_H / math.cos(math.atan((ZF - ZB) / (2 * PY)))


def strut(name, a, b, s, mat, **kw):
    """A square timber from a to b in the x-z plane (s x s section)."""
    dx, dz = b[0] - a[0], b[2] - a[2]
    L = math.hypot(dx, dz)
    box(name, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), (s, s, L), mat, bevel=.006, seg=1, rot=(0, math.atan2(dx, dz), 0), **kw)


def bracket(name, x, y, zt, sg, L, h, mat, t=.05):
    """A 雀替-style bracket board under a beam beside a post: flat top on the beam's underside, a curved underside with two small
    scallops running from the post face (x, height h) out to a point at L; sg = +1 runs towards +x. Plank t thick, centred on y."""
    n = 16; V, F = [], []
    def low(u):
        return -h * (1 - u) ** 1.7 - .012 * abs(math.sin(3 * math.pi * u)) * (1 - u) - .016 * (1 - u)
    for yy in (y - t / 2, y + t / 2):
        for i in range(n + 1):
            u = i / n
            V.append((x + sg * L * u, yy, zt)); V.append((x + sg * L * u, yy, zt + low(u) - .004 * (u > .98)))
    m = 2 * (n + 1)
    for i in range(n):
        a, b = 2 * i, 2 * i + 2
        F.append((a, b, b + 1, a + 1)); F.append((m + a, m + a + 1, m + b + 1, m + b))      # the two faces
        F.append((a, m + a, m + b, b)); F.append((a + 1, b + 1, m + b + 1, m + a + 1))      # top, underside
    F.append((0, 1, m + 1, m)); F.append((2 * n, m + 2 * n, m + 2 * n + 1, 2 * n + 1))      # post end, tip
    o = mesh(name, V, F, mat, group='Wood', grain='x', uvw=.7)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o


def boards_x(R, x0, x1, lo=.17, hi=.23):
    """Split x0..x1 into board widths."""
    out, x = [], x0
    while x < x1 - 1e-6:
        w = R.uniform(lo, hi)
        if x1 - x - w < lo * .6: w = x1 - x
        out.append((x, min(x1, x + w))); x += w
    return out


# ------------------------------------------------------------------ posts and the plank-roof frame
def posts(P, R, top_front, top_back):
    S['posts'] = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * PX, sy * PY
            rbox('Post_Pad', (x, y, .05), (.26, .26, .1), P['stone'][(sx + sy) // 2 % 2], r=.018, amp=.004, freq=3., hew=1, chips=1,
                 seed=10 + 3 * (sx + 1) + (sy + 1) + 7 * (VAR['cab'] < 0) + 13 * bool(VAR.get('worn')), div=.2, flat='zZ', group='Stone')
            zt = top_front if sy < 0 else top_back
            box('Post', (x, y, (.1 + zt) / 2), (POST, POST, zt - .1 + .002), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
            S['posts'].append((x, y, zt))


def plank_frame(P, R):
    posts(P, R, ZF - BEAM_H, ZB - BEAM_H)
    for y, zt, nm in ((-PY, ZF, 'Front'), (PY, ZB, 'Back')):
        box(f'Beam_{nm}', (0., y, zt - BEAM_H / 2), (2 * PX + .6, BEAM_W, BEAM_H), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    # side ties, front post to back post, tenoned through both
    for x in (-PX, PX):
        box('Side_Tie', (x, 0., 1.86), (.09, 2 * PY + POST + .006, .11), P['timber'], bevel=.008, seg=2, group='Wood', grain='y')
    # brackets (雀替) under the front beam either side of each front post
    for x in (-PX, PX):
        sg = 1 if x < 0 else -1
        bracket('Beam_Bracket', x + sg * POST / 2, -PY, ZF - BEAM_H, sg, .44, .3, P['timber'])
        bracket('Beam_Bracket', x - sg * POST / 2, -PY, ZF - BEAM_H, -sg, .22, .16, P['timber'])
    # rafters on the two beams, front overhang to RY0, back to RY1
    S['rafters'] = []
    for x in (-1.66, -1.1, -.55, 0., .55, 1.1, 1.66):
        x += R.uniform(-.02, .02)
        RF.sweep_box('Rafter', [(x, RY0 + .05, zr(RY0 + .05)), (x, RY1 - .04, zr(RY1 - .04))], .07, RAF_H, P['timber'], group='Wood', grain='y', uvw=.7)
        S['rafters'].append(x)
    # a fascia board across the front ends of the rafters, under the boards
    box('Fascia', (0., RY0 + .0375, zr(RY0 + .0375) - .06), (RX1 - RX0 - .1, .025, .12), P['timber'], bevel=.004, seg=1, rot=(math.atan((ZF - ZB) / (2 * PY)), 0, 0),
        group='Wood', grain='x')


def plank_roof(P, R):
    """Boards running down the slope side by side, battens nailed over the joints; C: three newer boards let in."""
    new = {3, 9, 10} if VAR.get('worn') else set()
    joints, bds = [], boards_x(R, RX0, RX1, .19, .25)
    for i, (a, b) in enumerate(bds):
        cx = (a + b) / 2
        y0 = RY0 + R.uniform(-.012, .012); y1 = RY1 + R.uniform(-.02, .008)
        lift = R.uniform(0., .003)
        mat = P['new_board'] if i in new else P['roof_board']
        RF.sweep_box('Roof_Board', [(cx, y0, zr(y0) + BT + lift), (cx, y1, zr(y1) + BT + lift)], b - a - .006, BT, mat, group='Wood', grain='y', uvw=.9)
        joints.append(b)
    for xj in joints[:-1]:
        ya, yb = RY0 + .015, RY1 - .02
        RF.sweep_box('Roof_Batten', [(xj, ya, zr(ya) + BT + .003 + .018), (xj, yb, zr(yb) + BT + .003 + .018)], .055, .02, P['roof_board'], group='Wood', grain='y', uvw=.6)
    if VAR.get('worn'):          # a short board nailed across a split near the low edge
        a, b = min(bds[1:-1], key=lambda ab: abs((ab[0] + ab[1]) / 2 + .75))       # on one board, between its battens
        cx, ya = (a + b) / 2, RY1 - .55
        RF.sweep_box('Roof_Patch_Board', [(cx, ya, zr(ya) + BT + .019), (cx, ya + .3, zr(ya + .3) + BT + .019)], b - a - .075, .018, P['new_board'], group='Wood', grain='y', uvw=.6)


# ------------------------------------------------------------------ the tile roof frame (B)
def tile_frame(P, R):
    under = VR.under
    b1 = min(under(x, s * PY) for x in (-PX, 0., PX) for s in (-1, 1)) - .03
    posts(P, R, b1 - BEAM_H, b1 - BEAM_H)
    S['beam_top'] = b1
    for sy in (-1, 1):
        box('Eave_Beam', (0., sy * PY, b1 - BEAM_H / 2), (2 * PX + .3, BEAM_W, BEAM_H), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    for x in (-PX, PX):
        sg = 1 if x < 0 else -1
        bracket('Beam_Bracket', x + sg * POST / 2, -PY, b1 - BEAM_H, sg, .44, .3, P['timber'])
        bracket('Beam_Bracket', x - sg * POST / 2, -PY, b1 - BEAM_H, -sg, .22, .16, P['timber'])
        box('Tie_Beam', (x, 0., b1 + .055), (.12, 2 * PY + .14, .11), P['timber'], bevel=.01, seg=2, group='Wood', grain='y')
        zk = under(x, 0.) - .07 - .14
        box('King_Post', (x, 0., (b1 + .11 + zk) / 2), (.1, .1, zk - b1 - .11 + .004), P['timber'], bevel=.008, seg=2, group='Wood', grain='z')
        for sy in (-1, 1):
            yp = sy * .52; zp = under(x, yp) - .06 - .12
            box('Purlin_Strut', (x, yp, (b1 + .11 + zp) / 2), (.08, .08, zp - b1 - .11 + .004), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
    xe = abs(VR.CFG['x0']) + .12
    xs = [-xe + 2 * xe * j / 12 for j in range(13)]
    RF.sweep_box('Ridge_Purlin', [(x, 0., under(x, 0.) - .07) for x in xs], .13, .14, P['timber'], group='Wood', grain='x')
    for sy in (-1, 1):
        RF.sweep_box('Side_Purlin', [(x, sy * .52, under(x, sy * .52) - .06) for x in xs], .11, .12, P['timber'], group='Wood', grain='x')
    for side in (-1, 1):
        D = TILE_ROOF['depth_front' if side < 0 else 'depth_back']
        x = -1.5
        while x <= 1.51:
            if min(abs(x - k) for k in (-PX, PX)) > .1:
                ys = [side * (.08 + (D - .06 - .08) * j / 10) for j in range(11)]
                RF.sweep_box('Rafter', [(x, y, under(x, y) - .03) for y in ys], .06, .06, P['timber'], group='Wood', grain='y', detail=1)
            x += .5
    # eave blocks between the beams and the boards
    for sy in (-1, 1):
        for x in (-PX, 0., PX):
            zt = under(x, sy * PY)
            if zt - b1 > .03:
                box('Eave_Block', (x, sy * PY, (b1 + zt) / 2), (.1, .1, zt - b1 + .004), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')


def tile_roof(P):
    def cell(kind, side, x, k, r):
        roll = 4 if kind == 'roll' else 0
        if k < 3 and r < .42 or k < 6 and r < .2 or r < .07: return 2 + roll        # moss along the eaves, a little higher up
        if r > .94: return 3 + roll
        return (0 if r < .55 else 1) + roll
    for side in (-1, 1):
        RF.tiles(P, side, cell=cell)
        VR.underlay(P, side)
        VR.eave_caps(P, side)
    VR.ridge(P); VR.barge_boards(P)


# ------------------------------------------------------------------ back wall, side wall
def back_wall(P, R, zt):
    yw = PY + POST / 2 + .002 + WALL_T / 2
    for a, b in boards_x(R, -PX - POST / 2, PX + POST / 2):
        box('Back_Board', ((a + b) / 2, yw + R.uniform(-.002, .002), (.05 + zt) / 2), (b - a - .005, WALL_T, zt - .05), P['boards'], bevel=.003, seg=1, group='Wood', grain='z', uvw=.8)
    for z in (.32, 1.5):
        box('Wall_Rail', (0., PY + .041, z), (2 * PX - POST - .002, .042, .09), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
    S['wall_y'] = yw - WALL_T / 2


def side_wall(P, R):
    """C: a half-height plank wall on the left side, nailed to two rails between the posts, a cap rail on top."""
    xw = -PX - POST / 2 - .002 - WALL_T / 2
    h = .98
    for a, b in boards_x(R, -PY - POST / 2, PY + POST / 2):
        box('Side_Board', (xw + R.uniform(-.002, .002), (a + b) / 2, (.05 + h) / 2), (WALL_T, b - a - .005, h - .05), P['boards'], bevel=.003, seg=1, group='Wood', grain='z', uvw=.8)
    for z in (.25, .82):
        box('Side_Rail', (-PX - .04, 0., z), (.04, 2 * PY - POST - .002, .08), P['timber'], bevel=.005, seg=1, group='Wood', grain='y')
    box('Side_Cap', (xw - .004, 0., h + .02), (.1, 2 * PY + .2, .04), P['timber'], bevel=.006, seg=1, group='Wood', grain='y')


# ------------------------------------------------------------------ shelves and the drawer cabinet
def shelves(P, R, x0, x1):
    yb = S['wall_y'] - .05          # in front of the wall rails
    yf = yb - .34
    S['shelf'] = (x0, x1, yf, yb, [])
    for x in (x0 - .0225, x1 + .0225):
        for y in (yf + .0225, yb - .0225):
            box('Shelf_Upright', (x, y, .975), (.045, .045, 1.95), P['timber'], bevel=.005, seg=1, group='Wood', grain='z')
    for k, z in enumerate((.14, .56, .98, 1.4, 1.84)):
        for a, b in ((yf, (yf + yb) / 2 - .002), ((yf + yb) / 2 + .002, yb)):         # two boards per shelf
            box('Shelf_Board', ((x0 + x1) / 2, (a + b) / 2, z), (x1 - x0, b - a, .025), P['plank'], bevel=.003, seg=1, group='Wood', grain='x', uvw=.8)
        for x in (x0 + .015, x1 - .015):     # cleats under the board ends, screwed to the uprights
            box('Shelf_Cleat', (x, (yf + yb) / 2, z - .0125 - .011), (.03, yb - yf - .1, .022), P['timber'], bevel=.003, seg=1, group='Wood', grain='y', detail=1)
        S['shelf'][4].append(z + .0125)


def cabinet(P, R, xc):
    """A drawer cabinet of the herb-shop kind: 5 rows of 4 drawers in a plank carcass on a recessed plinth; round iron ring pulls."""
    yb = S['wall_y'] - .05; yf = yb - CAB_D
    xa, xb = xc - CAB_W / 2, xc + CAB_W / 2
    zp = .08
    S['cabinet'] = (xa, xb, yf, yb, CAB_H)
    box('Cabinet_Plinth', (xc, (yf + yb) / 2 + .02, zp / 2), (CAB_W - .06, CAB_D - .07, zp), P['timber'], bevel=.004, seg=1, group='Wood', grain='x')
    for x in (xa + .0125, xb - .0125):
        box('Cabinet_Side', (x, (yf + yb) / 2, (zp + CAB_H - .03) / 2), (.025, CAB_D, CAB_H - .03 - zp - .001), P['cabinet'], bevel=.003, seg=1, group='Wood', grain='z')
    box('Cabinet_Top', (xc, (yf + yb) / 2 - .01, CAB_H - .015), (CAB_W + .04, CAB_D + .02, .03), P['cabinet'], bevel=.006, seg=2, group='Wood', grain='x')
    box('Cabinet_Bottom', (xc, (yf + yb) / 2, zp + .0125), (CAB_W - .052, CAB_D, .025), P['cabinet'], bevel=.002, seg=1, group='Wood', grain='x')
    box('Cabinet_Back', (xc, yb - .008, (zp + CAB_H) / 2), (CAB_W - .052, .016, CAB_H - zp - .062), P['cabinet'], bevel=.002, seg=1, group='Wood', grain='z')
    ix0, ix1, iz0, iz1 = xa + .025, xb - .025, zp + .025, CAB_H - .03
    dv = .018
    cw = (ix1 - ix0 - (COLS - 1) * dv) / COLS; rh = (iz1 - iz0 - (ROWS - 1) * dv) / ROWS
    for r in range(1, ROWS):
        z = iz0 + r * rh + (r - .5) * dv
        box('Cabinet_Rail', ((ix0 + ix1) / 2, yf + .03, z), (ix1 - ix0 - .002, .06, dv), P['cabinet'], bevel=.002, seg=1, group='Wood', grain='x')
    for c in range(1, COLS):
        x = ix0 + c * cw + (c - .5) * dv
        box('Cabinet_Stile', (x, yf + .032, (iz0 + iz1) / 2), (dv, .06, iz1 - iz0 - .002), P['cabinet'], bevel=.002, seg=1, group='Wood', grain='z')
    out = None
    if VAR.get('worn'): out = (1, 2)             # C: one drawer pulled out
    S['drawers'] = 0
    for r in range(ROWS):
        for c in range(COLS):
            x = ix0 + c * (cw + dv) + cw / 2; z = iz0 + r * (rh + dv) + rh / 2
            pull = .16 if (r, c) == out else 0.
            yd = yf - .006 - pull
            box('Drawer_Front', (x, yd + .01, z), (cw - .006, .02, rh - .006), P['cabinet'], bevel=.003, seg=1, group='Wood', grain='x', uvw=.6)
            cyl('Drawer_Pull_Plate', (x, yd - .002, z + .012), .018, .004, P['iron'], axis='y', verts=12, bevel=0., detail=1)
            torus('Drawer_Pull_Ring', (x, yd - .0065, z - .002), .015, .0028, P['iron'], rot=(math.pi / 2, 0, 0), major=12, minor=4, detail=1, uvw=.5)
            S['drawers'] += 1
            if pull:         # the drawer box behind its front, and a pocket behind the opening so the gap does not show the carcass empty
                for sx in (-1, 1):
                    box('Drawer_Side', (x + sx * (cw / 2 - .012), yd + .02 + .11, z - .01), (.01, .22, rh - .04), P['cabinet'], bevel=.002, seg=1, group='Wood', grain='y', detail=1)
                box('Drawer_Floor', (x, yd + .02 + .11, z - rh / 2 + .022), (cw - .034, .22, .008), P['cabinet'], bevel=.001, seg=1, group='Wood', grain='y', detail=1)
                box('Drawer_Pocket_Back', (x, yf + .24, z), (cw - .016, .01, rh - .016), P['cabinet'], bevel=0., seg=1, group='Wood', grain='x', detail=1)
                for sx in (-1, 1):
                    box('Drawer_Pocket_Side', (x + sx * (cw / 2 - .004), yf + .145, z), (.008, .19, rh), P['cabinet'], bevel=0., seg=1, group='Wood', grain='y', detail=1)
                for sz in (-1, 1):
                    box('Drawer_Pocket_Cap', (x, yf + .145, z + sz * (rh / 2 - .004)), (cw - .016, .19, .008), P['cabinet'], bevel=0., seg=1, group='Wood', grain='x', detail=1)


# ------------------------------------------------------------------ the counter
def counter(P, R, x0, x1):
    H = COUNTER_H
    S['counter'] = (x0, x1, YC0, YC1, H)
    for a, b in ((YC0 - .03, (YC0 + YC1) / 2), ((YC0 + YC1) / 2 + .004, YC1 + .02)):       # two thick planks
        box('Counter_Top', ((x0 + x1) / 2 + R.uniform(-.006, .006), (a + b) / 2, H - .025), (x1 - x0 + .06, b - a, .05), P['plank'], bevel=.008, seg=2, group='Wood', grain='x', uvw=1.)
    for a, b in boards_x(R, x0, x1, .16, .22):
        box('Counter_Board', ((a + b) / 2, YC0 + .0125 + R.uniform(-.002, .002), (.03 + H - .051) / 2), (b - a - .005, .025, H - .051 - .03), P['door'], bevel=.003, seg=1,
            group='Wood', grain='z', uvw=.9)
    for x in (x0 + .0125, x1 - .0125):
        box('Counter_End', (x, (YC0 + .026 + YC1) / 2, (.03 + H - .051) / 2), (.025, YC1 - YC0 - .026, H - .051 - .03), P['door'], bevel=.003, seg=1, group='Wood', grain='z')
        box('Counter_Cleat', (x + (.026 if x < (x0 + x1) / 2 else -.026), (YC0 + YC1) / 2 + .01, .38), (.026, YC1 - YC0 - .07, .03), P['timber'], bevel=.003, seg=1,
            group='Wood', grain='y', detail=1)
    # a frame on the front: a rail under the top and a kick rail at the foot, nailed over the boards
    box('Counter_Front_Rail', ((x0 + x1) / 2, YC0 - .009, H - .1), (x1 - x0, .018, .07), P['timber'], bevel=.004, seg=1, group='Wood', grain='x')
    box('Counter_Kick_Rail', ((x0 + x1) / 2, YC0 - .009, .1), (x1 - x0, .018, .12), P['timber'], bevel=.004, seg=1, group='Wood', grain='x')
    box('Counter_Back_Rail', ((x0 + x1) / 2, YC1 - .02, H - .1), (x1 - x0 - .052, .04, .098), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
    box('Counter_Shelf', ((x0 + x1) / 2, (YC0 + YC1) / 2 + .01, .38 + .015 + .0125), (x1 - x0 - .052, YC1 - YC0 - .07, .025), P['plank'], bevel=.003, seg=1, group='Wood', grain='x', uvw=.6)
    S['counter_shelf_z'] = .38 + .015 + .025


def stool(P, sx, sy):
    with xf(T(sx, sy, 0.) @ RZ(-.1)):
        box('Stool_Top', (0., 0., .455), (.36, .22, .03), P['plank'], bevel=.004, seg=2, group='Wood', grain='x')
        for x in (-.14, .14):
            for y in (-.07, .07):
                box('Stool_Leg', (x, y, .22), (.04, .04, .44), P['timber'], bevel=.004, seg=1, group='Wood', grain='z')
        for y in (-.07, .07):
            box('Stool_Rail', (0., y, .14), (.24, .025, .03), P['timber'], bevel=.003, seg=1, group='Wood', grain='x')
    S['stool'] = (sx, sy)


def blind(P, R, zb):
    """C: a split-bamboo blind rolled up under the front beam, held by two hemp cords from nails in the beam's face."""
    x0, x1 = -1.05, .65
    yc, zc, r = -PY - BEAM_W / 2 - .05, zb - .05, .042
    cyl('Blind_Roll', ((x0 + x1) / 2, yc, zc), r, x1 - x0, P['blind'], axis='x', verts=16, bevel=.004, grain='x')
    for x in (x0 + .25, x1 - .25):
        torus('Blind_Cord_Loop', (x, yc, zc), r + .004, .0045, P['twine'], rot=(0, math.pi / 2, 0), major=16, minor=4, detail=1, uvw=.5)
        zn = zb + .07
        cyl('Blind_Nail', (x, -PY - BEAM_W / 2 - .006, zn), .006, .016, P['iron'], axis='y', verts=8, bevel=0., detail=1)
        rope('Blind_Cord', [(x, -PY - BEAM_W / 2 - .01, zn - .004), (x, yc + r * .55, zc + r * .8)], .0045, P['twine'], detail=1, uvw=.5)


# ------------------------------------------------------------------ collision
def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    for x, y, zt in S['posts']:
        prism(x - .1, x + .1, y - .1, y + .1, 0., zt)
    yw = S['wall_y']
    prism(-PX - .07, PX + .07, yw - .06, yw + WALL_T + .01, 0., S['wall_top'])
    x0, x1, y0, y1, H = S['counter']
    prism(x0 - .03, x1 + .03, y0 - .04, y1 + .03, 0., H + .25)                 # chest high so nobody stands on it
    a, b, c, d, _ = S['shelf']; prism(a - .05, b + .05, c - .01, d + .01, 0., 1.9)
    a, b, c, d, h = S['cabinet']; prism(a - .02, b + .02, c - .02 - (.17 if VAR.get('worn') else 0.), d, 0., h + .25)
    sx, sy = S['stool']; prism(sx - .22, sx + .22, sy - .16, sy + .16, 0., .55)
    if VAR.get('side_wall'): prism(-PX - .1, -PX + .02, -PY - .1, PY + .1, 0., 1.02)
    if VAR['roof'] == 'plank':
        prism(RX0, RX1, RY0, RY1, ZB, ZF + .2)
    else:
        zt = VR.under(0., 0.) - .06; zb = S['beam_top']
        ys = [RY0 + (RY1 - RY0) * i / 200 for i in range(201)]
        for k in range(4):
            za, zk = zb + (zt - zb) * k / 4, zb + (zt - zb) * (k + 1) / 4
            inside = [y for y in ys if VR.under(0., y) - .03 >= zk]
            if inside: prism(-1.6, 1.6, min(inside), max(inside), za, zk)
    return V, F


# ------------------------------------------------------------------ build
def build_ms02(P, v='A'):
    global VAR
    VAR = VARIANTS[v]
    R = random.Random(VAR['seed'])
    cs = VAR['cab']
    if VAR['roof'] == 'plank':
        plank_frame(P, R); plank_roof(P, R)
        wall_top = ZB - .002
        front_bottom = ZF - BEAM_H
    else:
        import vl_roof; vl_roof.MOSS3D = dict(p_pan=.5, p_roll=.35)
        VR.configure(**TILE_ROOF)
        tile_roof(P); tile_frame(P, R)
        wall_top = S['beam_top'] - .002
        front_bottom = S['beam_top'] - BEAM_H
    S['wall_top'] = wall_top
    back_wall(P, R, wall_top)
    if VAR.get('side_wall'): side_wall(P, R)
    # cabinet on one side of the back wall, shelves on the other; the counter's gap on the cabinet's side
    xc = cs * (PX - .06 - .04 - CAB_W / 2)
    cabinet(P, R, xc)
    sx0, sx1 = (-PX + .11, -.22) if cs > 0 else (.22, PX - .11)
    shelves(P, R, sx0, sx1)
    cx0, cx1 = (-PX + .1, .5) if cs > 0 else (-.5, PX - .1)
    counter(P, R, cx0, cx1)
    stool(P, -cs * .45, YC1 + .38)
    if VAR.get('blind'): blind(P, R, front_bottom)
    S['front_bottom'] = front_bottom
    # sockets: goods on the counter, the shelves and the cabinet top; a lantern and a sign at the front beam; vendor and customer
    for i, x in enumerate((cx0 + .3, (cx0 + cx1) / 2, cx1 - .3)):
        socket(f'Socket_Counter_{i}', (x, (YC0 + YC1) / 2, COUNTER_H))
    socket('Socket_Counter_Under', ((cx0 + cx1) / 2, (YC0 + YC1) / 2 + .01, S['counter_shelf_z']))
    a, b, c, d, zs = S['shelf']
    for k, z in enumerate(zs):
        socket(f'Socket_Shelf_{k}', ((a + b) / 2, (c + d) / 2, z))
    socket('Socket_Cabinet_Top', (xc, (S['cabinet'][2] + S['cabinet'][3]) / 2, CAB_H))
    socket('Socket_Lantern', (-cs * 1.05, -PY - BEAM_W / 2 - .05, front_bottom - .02))
    socket('Socket_Sign', (0., -PY - BEAM_W / 2 - .01, front_bottom + BEAM_H / 2), rot=(0, 0, math.pi))
    socket('Socket_Vendor', ((cx0 + cx1) / 2, YC1 + .3, 0.))
    socket('Socket_Customer', ((cx0 + cx1) / 2, YC0 - .7, 0.), rot=(0, 0, math.pi))
    S['entry_x'] = (cx1 + (PX - POST / 2)) / 2 if cs > 0 else (cx0 - (PX - POST / 2)) / 2
    S['collision_mesh'] = collision()
    S['prop'] = dict(kind='mshed')
    __import__('vl_house').occluded_uvw()


ROOF_ZH = dict(plank='單坡木板頂', tile='雙坡小黛瓦頂')


def note(v):
    V = VARIANTS[v]
    side = '右' if V['cab'] > 0 else '左'
    roof = ('單坡木板頂：板子順著坡一片片並排、接縫上釘壓條，前高後低把雨水排到後面，屋頂板風吹日曬成灰褐色' if V['roof'] == 'plank' else
            '雙坡小黛瓦頂：VL 筒瓦板瓦（和 VL01–05、VH01–04 同一套），橫樑上立短柱頂住脊檁和兩道檁條，屋簷一帶有點苔')
    extra = ('；這件比較舊：左側一道半人高的木板牆，屋頂換過三片新板、低處釘了一塊補板，一個抽屜拉出來，前樑下捲著一捲竹簾（兩條麻繩吊在樑面的釘子上）'
             if V.get('worn') else '')
    return (f'木棚攤 {v}（3.5 × 2.5 m，{ROOF_ZH[V["roof"]]}；概念圖 1 樹下廣場一圈木棚、概念圖 2 右側店面的層架與櫃台）：四根方柱立在石柱礎上，前後樑、兩側繫樑，前面兩角有斜撐；'
            f'{roof}。後面一道直板牆釘在兩道橫檔上；牆前{side}邊一座藥鋪式抽屜櫃（五層四列二十個抽屜、圓鐵環拉手，底下內縮台座），另一邊一座五層開放層架；'
            f'前面一道木板櫃台（兩塊厚檯面、直板正面、裡面一層隔板），抽屜櫃那一側留一道缺口給攤主進出，櫃台後一張板凳{extra}。'
            '貨（ST01、BK01）和掛串（YP08）是別的件，這裡只有接口。碰撞：四根柱、後牆、櫃台（加高到胸口）、層架、抽屜櫃、板凳、屋頂；棚下可以走。')


def register(ASSETS):
    for v, V in VARIANTS.items():
        tile = V['roof'] == 'tile'
        ASSETS[f'MS02_TimberStall_{v}'] = dict(
            zh=f'木棚攤 {v}（3.5 × 2.5 m，{ROOF_ZH[V["roof"]]}{"，舊" if V.get("worn") else ""}）', kind='mshed', cond='diligent',
            palette=(lambda v=v: palette(v)), build=(lambda P, v=v: build_ms02(P, v)),
            limit=(3.5, 2.5, 3.2), tex=2048, ver='v001', box=((-1.75, -1.26, 0.), (1.75, 1.24, 3.2)), ref='MS02/MS02-concept', slot='A1_QingxiVillage_MarketShed',
            minTier='standard', clamp_max=.03, uv_shape='CONVEX', atlases={'Main': ['Main', 'Detail_Small', 'Stone', 'Wood']}, hidden_uvw_scale=.25,
            origin='centre of the footprint at ground level, front (the customers\' side) -Y',
            method='procedural mesh construction (art/source/village-houses-b/ms_shed.py' + (', roof on vh_roof.py' if tile else '') + '); procedural shaders baked to one 2048 atlas '
                   '(Main, one material)' + ('; roof tiles on the shared 1024 VL tile texture (VL_Shared)' if tile else ''),
            reference='art/references/MS02/ (crops of A1_concept_1_overview plaza sheds and A1_concept_2_entry right-hand shop front; sizes from the work pack)',
            based_on='new piece (work pack 2026-11-28 MS02); timber and board shaders from vh_wood (VH01-05)' + ('; VL pan-and-roll tiles via vh_roof' if tile else ''),
            note=note(v))


# ------------------------------------------------------------------ measured checks
def mshed_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    col = _bvh([S['collision_obj']]) if S.get('collision_obj') else None
    x0, x1, y0, y1, H = S['counter']
    down = lambda x, y, z=6.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    over = [down(x, (y0 + y1) / 2) for x in (x0 + .3, (x0 + x1) / 2, x1 - .3)]
    check('roof_over_counter', all(o is not None and 2.2 < o < 3.2 for o in over), {'roof_m': over})
    ct = down((x0 + x1) / 2, (y0 + y1) / 2, 1.5)
    check('counter_height', ct is not None and abs(ct - H) < .02, {'counter_top_m': ct, 'design_m': H})
    ex = S['entry_x']
    h = body((ex, -6., 1.85), (0, 1, 0))
    check('entry_head_room_1_85m', h is None or h[0].y > -PY + .2, {'entry_x_m': round(ex, 3), 'first_hit_y_m': round(h[0].y, 3) if h else None,
                                                                    'front_beam_bottom_m': round(S['front_bottom'], 3)})
    w = body((.1, 6., 1.0), (0, -1, 0))
    check('back_wall_closed', w is not None and abs(w[0].y - (S['wall_y'] + WALL_T)) < .01, {'wall_outer_y_m': round(w[0].y, 3) if w else None})
    check('drawer_cabinet_20_drawers', S['drawers'] == ROWS * COLS, {'drawers': S['drawers']})
    hits = []
    for x, y, zt in S['posts']:
        hh = body((x, y - 3. if y < 0 else y + 3., 1.2), (0, 1 if y < 0 else -1, 0))
        hits.append(round(hh[0].y, 3) if hh else None)
    check('four_posts', all(hh is not None for hh in hits), {'post_face_y_m': hits})
    out = {'roof_m': over, 'counter_top_m': ct, 'entry_x_m': round(ex, 3)}
    if col:
        blk = col(((x0 + x1) / 2, -3., .5), (0, 1, 0))
        gap = col((ex, -3., .5), (0, 1, 0))
        cab = S['cabinet']
        check('collision_counter_blocks_entry_open', blk is not None and abs(blk[0].y - (y0 - .04)) < .02 and gap is not None and gap[0].y > y1,
              {'counter_front_collision_y_m': round(blk[0].y, 3) if blk else None, 'entry_first_hit_y_m': round(gap[0].y, 3) if gap else None})
        out['entry_first_hit_y_m'] = round(gap[0].y, 3) if gap else None
    return out
