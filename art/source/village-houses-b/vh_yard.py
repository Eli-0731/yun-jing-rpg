"""VH05 house with a side wing round a small yard (work pack 2026-11-28 B-150h, batch A; two of them in the homes lane at (22, -22)).

Concept: docs/execution/2026-11-28/images/A1_concept_1_overview.png (upper right: houses round small yards, washing lines, a chimney)
and A1_concept_6_homes_lane.png. Lot 12 x 10 m. Origin: centre of the lot at ground level, front (the lane) -Y.

A main house (zheng fang) across the back of the lot, a lower side wing (xiang fang) at one side coming forward to the lane: an L round
the yard. Unlike VH02 (one roof running into the other in a valley, a walk on columns, its own plastered yard wall and gate) the two
here are separate buildings with a narrow gap between them, the main house has no walk but a stone platform and three steps up to its
middle door, the wing is the kitchen with a brick chimney on its ridge, and the yard is not walled by this asset: the work pack has the
yard wall built from R01 (the dry-stone wall kit), so the lane side and the far side are left clear along the lot edge and sockets mark
where the R01 runs start, turn and leave the gate. The yard keeps a 3 x 4 m patch for a vegetable bed and the washing (YP02 stands there).

Two of them: A (the wing on the left, a family that keeps it up) and B (mirrored, the wing on the right; an older couple, more moss).
The mirror is done in the layout (every x through mx(), walls placed by their outward side, roofs turned, not mirrored), so no part is
built with a negative scale and every face keeps its winding.
Shared with VL01-05 and VH01-04: the material set (vl_mats, vh_wood), the VL roof tiles on the VH roof curve (vh_roof.py), wall slabs,
windows, doors and plinths from vh_court.py, the three-atlas scheme (Main, Stone, Wood) of the export pipeline.
"""
import math, random, re
import bmesh
from mathutils import Vector, Matrix
from ti_core import S, box, cyl, mesh, torus, lathe, socket, xf, T, RZ, RX, leaf_petal
from cr_parts import rbox, sheet, set_float
import mk_mats as mm
import fr_parts as FP
import vl_mats
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
from vh_court import along, slab, window, door, plinth_rect, clay_jar, bamboo_tray, bamboo_basket, broom, PROP_UVW

# ------------------------------------------------------------------ layout (metres; the wing on the left; B mirrors x)
WT = .3
LOT = (6., 5.)                                        # half width, half depth
# main house
MX = 5.3; MY0, MY1 = 1.0, 4.3; MYC = 2.65              # walls' outer faces; ridge line
PL_M, WTOP_M = .45, 3.25
PLAT_Y = .1                                          # front edge of the platform in front of the main house
MAIN_ROOF = dict(z0=3.25, rise=1.8, depth_front=2.75, depth_back=2.2, xh=5.6, lift_eave=.14, lift_end=.05)
# side wing (kitchen)
WX0, WX1 = -5.3, -2.3; WY0, WY1 = -4.5, -1.2; WXC, WYC = -3.8, -2.85
PL_W, WTOP_W = .25, 2.75
WING_ROOF = dict(z0=2.85, rise=1.35, depth_front=2.0, depth_back=1.85, xh=1.85, lift_eave=.12, lift_end=.05)
CHIMNEY = (WXC, -1.55)
# yard
PATCH = (2.2, 5.2, -4.2, -.2)                         # 3 x 4 m: the vegetable bed (front part) and the washing (back part)
BED = (2.3, 5.1, -4.1, -1.9)
R01_Y, R01_X = -LOT[1] + .31, LOT[0] - .31            # the R01 walls' centre lines along the lane and the far side
GATE = (-.21, 1.19)                                   # 1.4 m gate; from its far post to the corner piece's leg is one 3 m R01 straight
VARIANTS = {'A': dict(m=1, cond='diligent', moss='A'), 'B': dict(m=-1, cond='elderly', moss='B')}
VAR = VARIANTS['A']


def mx(x):
    return VAR['m'] * x


# ------------------------------------------------------------------ the two roofs: each one's curve kept after it is built
ROOFS = {}


def roof_frame(name):
    if name == 'main': return T(0., MYC, 0.)
    a = math.pi / 2 if VAR['m'] > 0 else -math.pi / 2           # the wing's front slope (local -y) faces the yard
    return T(mx(WXC), WYC, 0.) @ RZ(a)


def under_roof(name, wx, wy):
    """Underside of the roof boards of `name` above the world point, or None outside its plan."""
    r = ROOFS[name]
    l = r['inv'] @ Vector((wx, wy, 0.))
    D = r['depth'][-1 if l.y < 0 else 1]
    if abs(l.x) > r['xedge'] or abs(l.y) > D: return None
    return r['z'](l.x, abs(l.y) / D) + RF.UNDER_TOP - RF.UNDER_T


def build_roof(P, name, cfg, cell):
    VR.configure(**cfg)
    M = roof_frame(name)
    ROOFS[name] = dict(z=VR.CFG['roof_z'], depth=dict(VR.CFG['depth']), xedge=abs(VR.CFG['x0']) + .3, inv=M.inverted())
    with xf(M):
        VR.build(P, cell=cell)


def palette(v='A'):
    cond = VARIANTS[v]['cond']
    P = vl_mats.palette(cond)
    vw.apply(P, cond)
    P['roof'] = RF.roof_material()
    cm = __import__('cr_mats')
    P['wall_stone'] = P['stone'] + [cm.stone('Dado_Stone_Warm', light=(.2, .19, .165), dark=(.085, .08, .07), ochre=(.24, .2, .14), moss=.6 if v == 'A' else .9, lichen=.5, crack=.5)]
    P['yard'] = cm.packed_earth('Yard_Earth', dark=(.09, .07, .045), light=(.26, .19, .115), moss=.15 if v == 'A' else .3)
    P['soil'] = cm.packed_earth('Bed_Soil', dark=(.04, .028, .018), light=(.12, .085, .055), moss=0.)
    P['brick'] = cm.stone('Chimney_Brick', light=(.28, .17, .12), dark=(.12, .075, .055), ochre=(.24, .15, .1), moss=.0, lichen=.15, crack=.3)
    P['soot'] = cm.stone('Chimney_Soot', light=(.05, .045, .04), dark=(.015, .014, .013), ochre=(.04, .035, .03), moss=0., lichen=0., crack=.2)
    P['weave_tray'] = mm.weave('Tray_Weave', (.41, .3, .145), (.105, .072, .036), reed=.012, block=.036, green_cast=.18, wobble=.006, strip_var=.42)
    P['weave_basket'] = mm.weave('Basket_Weave', (.34, .24, .115), (.13, .088, .042), reed=.016, block=.03, plain=True, green_cast=.04, wobble=.004)
    P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.09, .085, .05), straw=(.3, .24, .14))
    P['pole'] = mm.bamboo('Bamboo_Pole', green=(.09, .085, .045), straw=(.3, .23, .12))
    P['twine'] = mm.hemp('Hemp_Twine', (.2, .14, .065), twist=220.0)
    tm = __import__('ti_mats')
    P['greens'] = tm.plain('Bed_Greens', (.08, .17, .045), rough=.6, noise=.45, scale=25.)
    P['greens_dark'] = tm.plain('Bed_Greens_Dark', (.05, .11, .04), rough=.6, noise=.45, scale=25.)
    return P


# ------------------------------------------------------------------ walls: placed by their outward side, openings by world position
def wall_spec():
    """(name, centre (world), outward unit vector, length, openings [(world coord along the wall, w, sill, head, kind)], posts, plinth, top)."""
    m = VAR['m']
    side_out = lambda s: (s * m, 0.)                  # +1: away from the yard side (the wing's outer wall / main's far gable)...
    return [
        ('Main_Front', (0., MY0), (0., -1.), 2 * MX, [(0., 1.3, PL_M, PL_M + 2.25, 'shut'), (mx(-2.7), 1.1, PL_M + .95, PL_M + 2.0, 'window'),
                                                     (mx(2.7), 1.1, PL_M + .95, PL_M + 2.0, 'window')], (1, 1), PL_M, WTOP_M),
        ('Main_Back', (0., MY1), (0., 1.), 2 * MX, [(mx(1.8), .7, PL_M + 1.3, PL_M + 2.0, 'window')], (1, 1), PL_M, WTOP_M),
        ('Main_Gable_Wing', (mx(-MX), (MY0 + MY1) / 2), (-m, 0.), MY1 - MY0 - 2 * WT, [(MYC, .8, PL_M + 1.1, PL_M + 1.9, 'window')], (0, 0), PL_M, WTOP_M),
        ('Main_Gable_Far', (mx(MX), (MY0 + MY1) / 2), (m, 0.), MY1 - MY0 - 2 * WT, [(MYC, .8, PL_M + 1.1, PL_M + 1.9, 'window')], (0, 0), PL_M, WTOP_M),
        ('Wing_Yard', (mx(WX1), (WY0 + WY1) / 2), (m, 0.), WY1 - WY0, [(-2.2, .9, PL_W, PL_W + 2.05, 'shut'), (-3.7, .8, PL_W + .9, PL_W + 1.7, 'window')], (1, 1), PL_W, WTOP_W),
        ('Wing_Outer', (mx(WX0), (WY0 + WY1) / 2), (-m, 0.), WY1 - WY0, [(-2.8, .5, PL_W + 1.5, PL_W + 1.95, 'window')], (1, 1), PL_W, WTOP_W),
        ('Wing_Lane', ((mx(WX0) + mx(WX1)) / 2, WY0), (0., -1.), WX1 - WX0 - 2 * WT, [(mx(WXC), .6, PL_W + 1.2, PL_W + 1.8, 'window')], (0, 0), PL_W, WTOP_W),
        ('Wing_Back', ((mx(WX0) + mx(WX1)) / 2, WY1), (0., 1.), WX1 - WX0 - 2 * WT, [], (0, 0), PL_W, WTOP_W),
    ]


def wall_frame(c, out):
    a = math.atan2(out[0], -out[1])                    # RZ(a) takes local -y to `out`
    return T(c[0], c[1], 0.) @ RZ(a), a


def to_local_x(c, a, along):
    """World coordinate along the wall -> local x (the wall's local +x is RZ(a) applied to +x)."""
    ux, uy = math.cos(a), math.sin(a)
    if abs(ux) > .5: return (along - c[0]) * ux
    return (along - c[1]) * uy


def walls(P, R):
    for name, c, out, L, ops_w, posts, pl, top in wall_spec():
        M, a = wall_frame(c, out)
        ops = [(to_local_x(c, a, w), wd, sill, head, kind) for w, wd, sill, head, kind in ops_w]
        with xf(M):
            slab(f'Wall_{name}', L - .02, ops, pl - .02, top - .14, .0, WT, P['plaster'], P['plaster_in'])
            box(f'Wall_Plate_{name}', (0., .1, top - .07), (L + (.14 if any(posts) else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            box(f'Wall_Sill_Beam_{name}', (0., -.06, pl + .05), (L - .02, .08, .1), P['timber'], bevel=.01, seg=2, group='Wood', grain='x', uvw=.6)
            blocked = [(cx - w / 2 - .08, cx + w / 2 + .08) for cx, w, sill, head, kind in ops if kind != 'window']
            z = pl; zs = []
            while z < pl + .62:
                h = R.uniform(.2, .27); zs.append((z, min(z + h, pl + .66))); z += h
            for k, (za, zb) in enumerate(zs):
                x = -L / 2 + .12 + (.16 if k % 2 else 0.)
                while x < L / 2 - .14:
                    Ls = min(R.uniform(.32, .62), L / 2 - .12 - x)
                    if Ls < .14: break
                    if not any(p < x + Ls / 2 < q for p, q in blocked):
                        rbox(f'Dado_Stone_{name}', (x + Ls / 2, -.04, (za + zb) / 2), (Ls - .02, .12, zb - za - .02), R.choice(P['wall_stone']),
                             r=.025, amp=.008, freq=2.4, hew=2, chips=1, seed=int(x * 50 + k * 7 + len(name)), div=.3, group='Stone')
                    x += Ls
            for end, on in zip((-1, 1), posts):
                if on:
                    box(f'Wall_Post_{name}', (end * (L / 2 - .1), -.03, (pl - .03 + top) / 2), (.22, .2, top - pl + .03), P['timber'], bevel=.014, seg=2, group='Wood', grain='z')
            for cx, w, sill, head, kind in ops:
                box(f'Lintel_{name}', (cx, -.03, head + .06), (w + .3, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                if kind == 'window': window(P, R, f'Window_{name}_{cx:+.1f}', cx, sill, w, head - sill)
                else: door(P, cx, w, head, pl, ajar=False)
            if any(posts) and L > 5:
                box(f'Wall_Mid_Rail_{name}', (0., -.02, top - .44), (L - .2, .12, .1), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')


def infill(P, name, p0, p1, z0, mat, roof, n=16, inset=.08, t=.1):
    """Boards or plaster from z0 up to the roof boards along the wall line p0 -> p1; the outside is to the right of p0 -> p1."""
    (ax, ay), (bx, by) = p0, p1
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L; nx, ny = uy, -ux
    if VAR['m'] < 0: nx, ny = -nx, -ny                 # p0 -> p1 were given for the left-wing layout; mirrored, the outside swaps sides
    V, F = [], []
    for q in range(n + 1):
        x, y = ax + (bx - ax) * q / n, ay + (by - ay) * q / n
        zt = under_roof(roof, x, y)
        zt = (zt if zt is not None else z0) + .005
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
    m = VAR['m']
    # main: boards over the front and back plates, plaster gables
    infill(P, 'Eave_Infill_Main_Front', (mx(-MX + .06), MY0), (mx(MX - .06), MY0), WTOP_M, P['timber'], 'main', n=28)
    infill(P, 'Eave_Infill_Main_Back', (mx(MX - .06), MY1), (mx(-MX + .06), MY1), WTOP_M, P['timber'], 'main', n=28)
    infill(P, 'Gable_Main_Wing', (mx(-MX), MY1 - .02), (mx(-MX), MY0 + .02), WTOP_M - .012, P['plaster'], 'main', n=24, t=.16, inset=.1)
    infill(P, 'Gable_Main_Far', (mx(MX), MY0 + .02), (mx(MX), MY1 - .02), WTOP_M - .012, P['plaster'], 'main', n=24, t=.16, inset=.1)
    # wing: boards over the two long walls, plaster gables to the lane and to the main house
    infill(P, 'Eave_Infill_Wing_Yard', (mx(WX1), WY0 + .06), (mx(WX1), WY1 - .06), WTOP_W, P['timber'], 'wing', n=20)
    infill(P, 'Eave_Infill_Wing_Outer', (mx(WX0), WY1 - .06), (mx(WX0), WY0 + .06), WTOP_W, P['timber'], 'wing', n=20)
    infill(P, 'Gable_Wing_Lane', (mx(WX0 + .02), WY0), (mx(WX1 - .02), WY0), WTOP_W - .012, P['plaster'], 'wing', n=20, t=.16, inset=.1)
    infill(P, 'Gable_Wing_Back', (mx(WX1 - .02), WY1), (mx(WX0 + .02), WY1), WTOP_W - .012, P['plaster'], 'wing', n=20, t=.16, inset=.1)
    # king posts and rakes on the gables
    for x in (mx(-MX) - m * .07, mx(MX) + m * .07):
        zk = under_roof('main', x, MYC) - .1
        box('Gable_King_Post', (x, MYC, (WTOP_M + zk) / 2), (.08, .16, zk - WTOP_M), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
        RF.sweep_box('Gable_Rake', [(x, y, under_roof('main', x, y) - .001) for y in [MYC - MAIN_ROOF['depth_front'] + .02 + (MAIN_ROOF['depth_front'] + MAIN_ROOF['depth_back'] - .04) * j / 18 for j in range(19)]], .16, .14, P['timber'], group='Wood', grain='y')
    for y in (WY0 - .07, WY1 + .07):
        zk = under_roof('wing', mx(WXC), y) - .1
        box('Gable_King_Post', (mx(WXC), y, (WTOP_W + zk) / 2), (.16, .08, zk - WTOP_W), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
        xs = [WXC - WING_ROOF['depth_back'] + .02 + (WING_ROOF['depth_back'] + WING_ROOF['depth_front'] - .04) * j / 16 for j in range(17)]
        RF.sweep_box('Gable_Rake', [(mx(x), y, under_roof('wing', mx(x), y) - .001) for x in xs], .16, .14, P['timber'], group='Wood', grain='x')


# ------------------------------------------------------------------ plinths, the platform and steps, the yard
def plinths(P, R):
    lo, hi = sorted((mx(-MX - .15), mx(MX + .15)))
    plinth_rect(P, R, 'Main_Plinth', lo, hi, PLAT_Y, MY1 + .15, PL_M, 'FBLR')
    # the platform in front of the main house: flat slabs between the edge stones and the wall
    x = lo + .28
    while x < hi - .3:
        L = min(R.uniform(.7, 1.1), hi - .28 - x)
        rbox('Platform_Slab', (x + L / 2, (PLAT_Y + .28 + MY0) / 2, PL_M - .03), (L - .02, MY0 - PLAT_Y - .28 - .02, .06), P['stone'][R.randrange(2)],
             r=.015, amp=.004, freq=3., hew=1, chips=1, seed=200 + int(x * 10), div=.25, flat='zZ', group='Stone')
        x += L
    for j in range(3):                     # three steps of 0.15 m with 0.3 m treads down into the yard in front of the middle door
        h = PL_M * (j + 1) / 3
        rbox('Main_Step', (0., PLAT_Y - .3 * (3 - j) + .15, h / 2), (1.9 - j * .1, .32, h), P['stone'][j % 2], r=.02, amp=.004, freq=3., hew=1, chips=1,
             seed=300 + j, div=.25, flat='zZ', group='Stone')
    lo, hi = sorted((mx(WX0 - .15), mx(WX1 + .15)))
    plinth_rect(P, R, 'Wing_Plinth', lo, hi, WY0 - .15, WY1 + .15, PL_W, 'FBLR')
    rbox('Wing_Door_Step', (mx(WX1 + .41), -2.2, .06), (.5, 1.1, .12), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=330, div=.25, flat='zZ', group='Stone')


def yard(P, R):
    """Packed earth inside the lot's yard (up to the R01 walls' inner faces), the vegetable bed with its rows, the washing strip left clear."""
    xa, xb = sorted((mx(WX1 + .15), mx(R01_X - .31)))
    box('Yard_Earth', ((xa + xb) / 2, (R01_Y + .31 + PLAT_Y) / 2, .01), (xb - xa, PLAT_Y - R01_Y - .31, .02), P['yard'], bevel=0., uvw=.2)
    bx0, bx1 = sorted((mx(BED[0]), mx(BED[1]))); by0, by1 = BED[2], BED[3]
    # raised bed: soil 0.12 m, edged with split bamboo on short stakes
    box('Bed_Soil', ((bx0 + bx1) / 2, (by0 + by1) / 2, .02 + .05), (bx1 - bx0 - .06, by1 - by0 - .06, .1), P['soil'], bevel=.03, seg=2, uvw=.3)
    for (a, b) in (((bx0, by0), (bx1, by0)), ((bx1, by0), (bx1, by1)), ((bx1, by1), (bx0, by1)), ((bx0, by1), (bx0, by0))):
        along('Bed_Edge', (a[0], a[1], .1), (b[0], b[1], .1), .022, P['pole'], verts=8, group='Main', grain='x' if a[1] == b[1] else 'y')
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(2, int(L / .7))
        for k in range(n + 1):
            p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            along('Bed_Stake', (p[0], p[1], .01), (p[0], p[1], .14), .014, P['pole'], verts=6, group='Main', grain='z', detail=1)
    # five rows across the bed (along x) on ridged soil: leafy greens (rosettes of broad leaves) and two rows of scallions
    rows = 5
    for r in range(rows):
        y = by0 + .25 + (by1 - by0 - .5) * r / (rows - 1)
        box('Bed_Ridge', ((bx0 + bx1) / 2, y, .125), (bx1 - bx0 - .2, .16, .05), P['soil'], bevel=.02, seg=2, uvw=.3, detail=1)
        x = bx0 + .22
        while x < bx1 - .2:
            if r in (1, 3):
                FP.grass_tuft('Bed_Scallion', (x, y + R.uniform(-.02, .02), .145), R.randint(6, 9), R.uniform(.22, .3), P['greens'], R, lean=.12, detail=1, spread=.025)
                x += R.uniform(.12, .16)
            else:
                rosette(P, (x, y + R.uniform(-.025, .025), .145), R.uniform(.12, .16), P['greens_dark'] if r == 2 else P['greens'], R)
                x += R.uniform(.26, .32)


def rosette(P, c, rad, mat, R):
    """A head of leafy greens: 7-9 broad leaves from the centre, the inner ones upright, the outer ones laid out over the soil."""
    n = R.randint(7, 9); a0 = R.uniform(0, 2 * math.pi)
    for i in range(n):
        a = a0 + i * 2.39996                                    # golden angle, so the leaves do not line up
        inner = i >= n - 3
        L = rad * (.65 if inner else R.uniform(.9, 1.1)); up = math.radians(70 if inner else R.uniform(28, 42))
        tip = (c[0] + math.cos(a) * L * math.cos(up), c[1] + math.sin(a) * L * math.cos(up), c[2] + L * math.sin(up))
        leaf_petal('Bed_Leaf', c, tip, L * .42, mat, lift=-.25, detail=1)


# ------------------------------------------------------------------ settle stacked pieces
def unflush_ends(pieces, tol=.002, shift=.004):
    """After settle() two billets that now overlap can share an end plane (a cut end flush with its neighbour's: the .blend coplanar check
    finds them, they would z-fight). Each such pair: the later billet slides along its own length by a few millimetres."""
    def box3(o):
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return [min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)]
    moved = 0
    B = [box3(o) for o in pieces]
    for j in range(len(pieces)):
        # pick the smallest slide along its own length that keeps both its ends clear of every overlapping earlier billet's ends
        lo, hi = B[j]; ax = max(range(2), key=lambda i: hi[i] - lo[i])
        near = [B[i] for i in range(j) if not any(lo[k] > B[i][1][k] + .01 or hi[k] < B[i][0][k] - .01 for k in range(3))]
        ends = [e for l2, h2 in near for e in (l2[ax], h2[ax])]
        for d in (0., shift, -shift, 2 * shift, -2 * shift, 3 * shift, -3 * shift):
            if all(abs(lo[ax] + d - e) >= tol and abs(hi[ax] + d - e) >= tol for e in ends): break
        if d:
            v = Vector((0, 0, 0)); v[ax] = d
            pieces[j].matrix_world = Matrix.Translation(v) @ pieces[j].matrix_world
            B[j] = box3(pieces[j]); moved += 1
    # any other face shared too (two wedges' split faces side by side in one plane): the later piece steps 3 mm off along that face's normal
    def planes(o):
        M = o.matrix_world; nm = M.to_3x3().inverted().transposed(); out = []
        for p in o.data.polygons:
            if p.area < 1e-6: continue
            n = (nm @ p.normal).normalized(); out.append((n, n.dot(M @ p.center)))
        return out
    for _ in range(3):
        B = [box3(o) for o in pieces]; PL = [planes(o) for o in pieces]; changed = False
        for j in range(len(pieces)):
            lo, hi = B[j]
            for i in range(j):
                l2, h2 = B[i]
                if any(lo[k] > h2[k] + .001 or hi[k] < l2[k] - .001 for k in range(3)): continue
                hit = next((n for n, d in PL[j] for n2, d2 in PL[i] if n.dot(n2) > .9995 and abs(d - d2) < .0015), None)
                if hit is not None:
                    pieces[j].matrix_world = Matrix.Translation(hit * .003) @ pieces[j].matrix_world
                    B[j] = box3(pieces[j]); PL[j] = planes(pieces[j]); lo, hi = B[j]; moved += 1; changed = True
        if not changed: break
    S['unflushed'] = S.get('unflushed', 0) + moved
    return moved


def settle(pieces, support=(), step=.004, reach=.12):
    """vh_wood.stack now and then leaves a piece resting on nothing (a wedge over a gap, or a split-off sliver of a billet standing
    clear of its own billet; the FBX loose check finds them). Works on connected parts, not objects: each part that touches no other
    part lower down (nor the supports) is lowered in small steps until it does, bottom up, and again until nothing moves. Parts on the ground stay."""
    from mathutils.bvhtree import BVHTree
    units = []                                     # (object, vertex indices of one connected part)
    for o in list(pieces) + list(support):
        me = o.data; adj = {v.index: [] for v in me.vertices}
        for e in me.edges: a, b = e.vertices; adj[a].append(b); adj[b].append(a)
        seen = set()
        for v0 in adj:
            if v0 in seen: continue
            st, part = [v0], []; seen.add(v0)
            while st:
                x = st.pop(); part.append(x)
                for y in adj[x]:
                    if y not in seen: seen.add(y); st.append(y)
            units.append((o, set(part), o in pieces))
    def tree(u):
        o, part, _ = u; M = o.matrix_world; me = o.data
        idx = sorted(part); pos = {k: n for n, k in enumerate(idx)}
        V = [M @ me.vertices[k].co for k in idx]
        F = [tuple(pos[k] for k in p.vertices) for p in me.polygons if p.vertices[0] in part]
        return BVHTree.FromPolygons(V, F), min(v.z for v in V)
    built = [tree(u) for u in units]
    trees = [b[0] for b in built]; zmins = [b[1] for b in built]
    moved = 0
    for _ in range(6):
        n = 0
        for k in sorted(range(len(units)), key=lambda k: tree(units[k])[1]):
            o, part, mine = units[k]
            if not mine: continue
            t, zmin = tree(units[k])
            if zmin < .012: continue
            # only parts lower down hold a part up: a billet resting into the one above it is still loose
            others = [trees[j] for j in range(len(units)) if j != k and zmins[j] < zmin - .002]
            dl = o.matrix_world.inverted().to_3x3() @ Vector((0, 0, -step)); d = 0.
            while not any(t.overlap(b) for b in others) and d < reach:
                for q in part: o.data.vertices[q].co += dl
                d += step; t, _ = tree(units[k])
            if d and any(t.overlap(b) for b in others):
                # the last step sank it up to one step into its support (and lined its end faces up with the
                # neighbour's): halve back up to just touching, within step / 16, with nothing left inside
                lo, hi, at, unit = d - step, d, d, -dl / step
                for _ in range(4):
                    mid = (lo + hi) / 2
                    for q in part: o.data.vertices[q].co += unit * (at - mid)
                    at = mid; t, _ = tree(units[k])
                    if any(t.overlap(b) for b in others): hi = mid
                    else: lo = mid
                if at != lo:
                    for q in part: o.data.vertices[q].co += unit * (at - lo)
                    t, _ = tree(units[k])
            if d: n += 1; trees[k] = t; zmins[k] = tree(units[k])[1]; o.data.update()
        moved += n
        if not n: break
    S.setdefault('settled_pieces', 0); S['settled_pieces'] += moved
    print('SETTLED', moved, flush=True)
    return moved


# ------------------------------------------------------------------ the kitchen chimney on the wing's ridge
def chimney(P, R):
    cx, cy = mx(CHIMNEY[0]), CHIMNEY[1]
    z0 = under_roof('wing', cx, cy) - .25
    ztop = under_roof('wing', cx, cy) + .55 + .95
    w = .52; ch = .075; n = int((ztop - z0) / ch)
    box('Chimney_Core', (cx, cy, (z0 + ztop) / 2), (w - .06, w - .06, ztop - z0), P['mortar'], bevel=0., uvw=.15)
    k = 0
    for i in range(n):
        z = z0 + i * ch + ch / 2
        for side in range(4):
            # English-style corners: on even courses the x faces run the full width and the y faces stop inside them; odd courses swap,
            # so no two bricks overlap at a corner (two overlapping corner bricks shared a face plane)
            a = side * math.pi / 2; ux, uy = round(math.cos(a)), round(math.sin(a))
            full = (abs(ux) == 1) == (i % 2 == 0)
            Lf = w if full else w - .22
            for j in (-1, 1):
                L = Lf / 2 - .006
                c = (cx + ux * (w / 2 - .055) - uy * j * Lf / 4, cy + uy * (w / 2 - .055) + ux * j * Lf / 4)
                rbox('Chimney_Brick', (c[0], c[1], z), (.11, L, ch - .008) if abs(ux) == 1 else (L, .11, ch - .008), P['soot'] if i >= n - 3 or (i * 4 + side + j) % 7 == 0 else P['brick'],
                     r=.008, amp=.002, freq=4., hew=1, chips=1, seed=k, div=.08, flat='zZ', group='Stone')
                k += 1
    # cap: a tile slab on four corner bricks, the smoke gap under it
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('Chimney_Cap_Post', (cx + sx * (w / 2 - .06), cy + sy * (w / 2 - .06), ztop + .07), (.11, .11, .14), P['brick'], bevel=.006, seg=1, group='Stone', grain='z')
    rbox('Chimney_Cap', (cx, cy, ztop + .17), (w + .16, w + .16, .06), P['stone'][1], r=.01, amp=.003, freq=3., hew=1, chips=1, seed=999, div=.2, flat='zZ', group='Stone')
    socket('Socket_Chimney_Smoke', (cx, cy, ztop + .12))


# ------------------------------------------------------------------ things about the yard
def props(P, R):
    m = VAR['m']
    # by the wing's door: a water jar with a lid, a wash tub on a stand
    clay_jar(P, 'Water_Jar', (mx(WX1 + .45), -3.05, 0.02), .9, lid=True, seed=2.)
    # a bench on the main platform by the door, a broom against the main wall
    bx = mx(1.5)
    box('Bench_Top', (bx, MY0 - .25, PL_M + .4), (1.1, .28, .045), P['plank'], bevel=.006, seg=2, group='Wood', grain='x', uvw=.9)
    for dx in (-.42, .42):
        box('Bench_Leg', (bx + dx, MY0 - .25, PL_M + .19), (.05, .22, .38), P['timber'], bevel=.005, seg=1, group='Wood', grain='z')
    broom(P, R, (mx(-.98), MY0 - .14, PL_M), lean=math.radians(15.3) * m)
    # bamboo trays on pegs on the wing's yard wall, a basket under them
    # one between the wing's window and door, a bigger one on the main house's front wall left of the door
    cyl('Wall_Peg', (mx(WX1 + .05), -3.02, PL_W + 1.55), .015, .1, P['timber'], axis='x', verts=8, detail=1, group='Wood')
    with xf(T(mx(WX1 + .07), -3.02, PL_W + 1.55 - .24) @ RZ(m * math.pi / 2)):
        bamboo_tray(P, (0., 0., 0.), R=.22, tilt=math.radians(84))
    cyl('Wall_Peg', (mx(-1.6), MY0 - .05, PL_M + 1.75), .015, .1, P['timber'], axis='y', verts=8, detail=1, group='Wood')
    with xf(T(mx(-1.6), MY0 - .07, PL_M + 1.75 - .3)):
        bamboo_tray(P, (0., 0., 0.), R=.28, tilt=math.radians(84))
    bamboo_basket(P, 'Yard_Basket', (mx(WX1 + .5), -4.05, .02), .95)
    # the kitchen's firewood: a tidy stack in the gap between the two houses, under the main house's front eave (vh_wood.stack)
    fx0, fx1 = sorted((mx(-5.0), mx(-3.1)))
    for ys in (-.17, -.5):                 # two split poles under it keep the wood off the damp ground
        along('Firewood_Sleeper', (fx0 - .06, ys, .031), (fx1 + .06, ys, .031), .03, P['timber'], verts=8, group='Wood', grain='x')
    n0 = len(S['parts'])
    vw.stack('Firewood', fx0, fx1, -.05, 0., .065, .68, P['firewood'], R, R=(.055, .068), L=.6, stagger=True, cut=.015, uvw=1.5)
    settle(S['parts'][n0:], S['parts'][n0 - 2:n0])
    unflush_ends(S['parts'][n0:])
    if VAR['cond'] == 'elderly':        # B: an old couple: a second jar, a stool, a low stack of split wood by the wing
        clay_jar(P, 'Water_Jar_2', (mx(WX1 + .45), -3.6, .02), .7, lid=False, seed=4.)
        box('Stool_Top', (mx(1.0), -.4, .32), (.36, .26, .04), P['plank'], bevel=.006, seg=2, group='Wood', grain='x')
        for dx in (-.13, .13):
            box('Stool_Leg', (mx(1.0) + dx, -.4, .1625), (.04, .2, .295), P['timber'], bevel=.004, seg=1, group='Wood', grain='z')


def growth(P, R):
    m = VAR['m']
    for _ in range(42 if VAR['cond'] == 'elderly' else 26):
        r = R.random()
        if r < .3: x, y = R.uniform(-MX, MX), MY1 + .3          # behind the main house
        elif r < .5: x, y = mx(R.uniform(WX0, WX1)), WY0 - .3   # along the wing's lane gable
        elif r < .7: x, y = mx(WX0 - .3), R.uniform(WY0, WY1)   # outside the wing
        elif r < .85: x, y = mx(R.uniform(WX1 + .3, 1.8)), R.uniform(-4.2, -.4)   # yard edge by the wing
        else: x, y = mx(R.uniform(-MX, MX)), PLAT_Y - .12      # along the platform's edge stones
        if abs(x) < 1.1 and y < PLAT_Y and y > PLAT_Y - 1.0: continue     # the steps
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


# ------------------------------------------------------------------ collision
def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        x0, x1 = sorted((mx(x0), mx(x1)))
        FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    # main: plinth with the platform, the house body to the plates, the roof in steps under its curve (as VH04)
    prism(-MX - .15, MX + .15, PLAT_Y, MY1 + .15, 0., PL_M)
    prism(-MX, MX, MY0, MY1, PL_M, WTOP_M)
    for j in range(3):
        prism(-.95 + .05 * j, .95 - .05 * j, PLAT_Y - .3 * (3 - j), PLAT_Y - .3 * (2 - j), 0., PL_M * (j + 1) / 3)
    def roof_steps(name, xa, xb, ya, yb, zbase, n=5):
        """Boxes stepping up under the roof: along the axis across the ridge (y for main, x for the wing in world)."""
        if name == 'main':
            zr = under_roof('main', 0., MYC) - .06
            ys = sorted([ya + (yb - ya) * i / 200 for i in range(201)] + [MYC])
            for k in range(n):
                za, zb = zbase + (zr - zbase) * k / n, zbase + (zr - zbase) * (k + 1) / n
                inside = [y for y in ys if under_roof('main', 0., y) - .03 >= zb]
                if inside: prism(xa, xb, min(inside), max(inside), za, zb)
        else:
            zr = under_roof('wing', mx(WXC), WYC) - .06
            xs = sorted([xa + (xb - xa) * i / 200 for i in range(201)] + [WXC])
            for k in range(n):
                za, zb = zbase + (zr - zbase) * k / n, zbase + (zr - zbase) * (k + 1) / n
                inside = [x for x in xs if under_roof('wing', mx(x), WYC) - .03 >= zb]
                if inside: prism(min(inside), max(inside), ya, yb, za, zb)
    roof_steps('main', -MX, MX, MY0, MY1, WTOP_M)
    # wing
    prism(WX0 - .15, WX1 + .15, WY0 - .15, WY1 + .15, 0., PL_W)
    prism(WX0, WX1, WY0, WY1, PL_W, WTOP_W)
    roof_steps('wing', WX0, WX1, WY0, WY1, WTOP_W)
    prism(WX1 + .16, WX1 + .66, -2.75, -1.65, 0., .12)                       # the step stone at the wing door
    # the bed's edge (knee high in the game it is a low kerb; the soil is walkable): kerb only
    bx0, bx1, by0, by1 = BED
    prism(bx0 - .03, bx1 + .03, by0 - .03, by1 + .03, 0., .13)
    # props
    prism(WX1 + .1, WX1 + .8, -3.4, -2.7, 0., .7)                            # water jar
    prism(WX1 + .25, WX1 + .75, -4.3, -3.8, 0., .6)                          # basket (props get 0.6 m: above a step)
    prism(1.5 - .6, 1.5 + .6, MY0 - .4, MY0 - .1, PL_M, PL_M + .9)            # bench on the platform (0.9 m: grazing its corner must not lift you onto it)
    prism(-5.06, -3.04, -.66, -.04, 0., .7)                                    # firewood stack
    if VAR['cond'] == 'elderly':
        prism(WX1 + .15, WX1 + .75, -3.9, -3.3, 0., .55)
        prism(.8, 1.2, -.55, -.25, 0., .6)
    return V, F


# ------------------------------------------------------------------ build
def build_vh05(P, v='A'):
    global VAR
    VAR = VARIANTS[v]
    ROOFS.clear()
    import cr_parts; cr_parts.ROUGH = dict(div=.08, r=.012, amp=.009, freq=4.5)     # rough field stone for every coarse Stone part (cr_parts.rbox)
    import vl_roof; vl_roof.MOSS3D = dict(p_pan=.75, p_roll=.55)                  # cushions of real moss on the mossy tiles
    R = random.Random('VH05' + v)
    roll = lambda kind: 4 if kind == 'roll' else 0
    def cell(kind, side, x, k, r):
        if VAR['moss'] == 'A':            # kept up, but an old village roof all the same (concept 1): moss along both eaves, a few patches higher
            if k < 3 and r < (.4 if side == 1 else .3) or k < 7 and r < .14 or r < .05: return 2 + roll(kind)
            if r > .95: return 3 + roll(kind)
            return (0 if r < .62 else 1) + roll(kind)
        if k < 5 and r < .54 or k < 9 and r < .3 or k < 14 and r < .16 or r < .1: return 2 + roll(kind)      # old: moss over the lower slopes and up
        if r > .91: return 3 + roll(kind)
        return (0 if r < .5 else 1) + roll(kind)
    build_roof(P, 'main', MAIN_ROOF, cell)
    build_roof(P, 'wing', WING_ROOF, cell)
    for o in S['parts']:             # the second roof's tile objects get '.001' names; keep the _LOD<n> ending the preview and LOD code look for
        mt = re.fullmatch(r'Roof_Tiles_(-?1)_LOD(\d)\.\d+', o.name)
        if mt: o.name = f'Roof_Tiles_Wing_{mt.group(1)}_LOD{mt.group(2)}'
    plinths(P, R); walls(P, R); roof_fill(P)
    chimney(P, R)
    yard(P, R); props(P, R); growth(P, R)
    m = VAR['m']
    socket('Socket_Lane_Gate', ((mx(GATE[0]) + mx(GATE[1])) / 2, -LOT[1], 0.), rot=(0, 0, math.pi))
    socket('Socket_Main_Door', (0., MY0, PL_M))
    socket('Socket_Wing_Door', (mx(WX1), -2.2, PL_W))
    socket('Socket_Washing_YP02', (mx((PATCH[0] + PATCH[1]) / 2), (BED[3] + PATCH[3]) / 2, 0.), rot=(0, 0, 0.))
    socket('Socket_Vegetable_Bed', (mx((BED[0] + BED[1]) / 2), (BED[2] + BED[3]) / 2, .12))
    socket('Socket_Woodpile_R03', (mx(WX0 - .7), -2.8, 0.), rot=(0, 0, -m * math.pi / 2))
    # where the R01 dry-stone wall runs go (centre line, the wall's own start/end interfaces sit on these points)
    socket('Socket_R01_Lane_Start', (mx(WX1 + .15), R01_Y, 0.))
    socket('Socket_R01_Gate_Near', (mx(GATE[0]), R01_Y, 0.))
    socket('Socket_R01_Gate_Far', (mx(GATE[1]), R01_Y, 0.))
    socket('Socket_R01_Corner', (mx(R01_X), R01_Y, 0.))
    socket('Socket_R01_Side_End', (mx(R01_X), PLAT_Y, 0.))
    S['collision_mesh'] = collision()
    S['prop'] = dict(kind='vyard')
    __import__('vl_house').occluded_uvw()


NOTE_A = ('帶廂房的小院 A（概念圖 1 右上、概念圖 6）：12 × 10 m 地塊，後面一棟正房橫跨地塊，左邊一棟比較矮的廂房往巷子伸出來，L 形圍出右前方的小院。'
          '和 VH02 不同：兩棟分開蓋（中間留一條窄縫，不共用屋頂、沒有天溝），正房沒有前廊，前面是 0.55 m 寬的石平台和正中三級石階、對開門、兩扇直欞窗；'
          '廂房是灶間，長邊朝院子開門和窗，屋脊上一支磚煙囪（頂上石蓋，冒煙接口）；院牆不在這一件裡，照工作包用 R01 乾砌石牆接，'
          '巷子那一面和遠的那一側沿地界留空，接口標出 R01 的起點、院門兩邊、轉角和終點。院子夯土，右前方留 3 × 4 m：前半是竹片圍邊的菜畦（五行青菜），後半留空給 YP02 晾衣架。'
          '牆是石灰泥加亂石牆腳、木構架橫平豎直（沒有斜撐）。勤快人家：牆面乾淨、屋頂苔少。廂房門邊一口有蓋水缸、一只竹籃，廂房牆上木釘掛兩只竹匾，'
          '正房平台上一張長凳、一把掃帚。碰撞：兩棟屋子（門關著）、石基與平台、三級石階、廂房門前踏石、菜畦圍邊、水缸、竹籃、長凳；院子可以走。')
NOTE_B = ('帶廂房的小院 B：和 A 同一個配置左右相反（廂房在右邊，院子在左前方），老人家：牆面補過、屋頂苔多、石腳苔多；'
          '廂房門邊兩口水缸，院子裡多一張小凳。其他同 A。')


def register(ASSETS):
    common = dict(kind='vyard', limit=(12., 10., 6.5), tex=2048, tex_atlas={'Main': 4096, 'Stone': 4096, 'Wood': 4096}, hidden_uvw_scale=.25, ver='v001', box=((-6., -5., 0.), (6., 5., 6.5)), minTier='standard', clamp_max=.03,
                  uv_shape='CONVEX', atlases={'Main': ['Main', 'Detail_Small'], 'Stone': ['Stone'], 'Wood': ['Wood']},
                  origin='centre of the lot at ground level, front (the lane) -Y',
                  method='procedural mesh construction (art/source/village-houses-b/vh_yard.py, vh_roof.py, walls, windows, doors and props from vh_court.py); procedural shaders baked to three 4096 atlases (Main, Stone, Wood); roof tiles on the shared 1024 VL tile texture (VL_Shared)',
                  ref='VH05/VH05-concept1', reference='art/references/VH05/ (crop of A1_concept_1_overview upper right; proportions from the work pack written sizes, not measured from the image)')
    for v, zh, cond, note in (('A', '帶廂房的小院 A', 'diligent', NOTE_A), ('B', '帶廂房的小院 B（左右相反）', 'elderly', NOTE_B)):
        ASSETS[f'VH05_YardHouse_{v}'] = dict(common, zh=zh, cond=cond, palette=(lambda v=v: palette(v)), build=(lambda P, v=v: build_vh05(P, v)),
                                             slot='A1_QingxiVillage_YardHouse',
                                             based_on='new outline (work pack 2026-11-28 VH05, concept A1_concept_1_overview upper right); materials and roof tiles shared with VL01-05 and VH01-04',
                                             note=note)


# ------------------------------------------------------------------ measured checks
def vyard_checks(aid, check, cfg):
    from vl_checks import _bvh
    from ti_core import S as S_
    body = _bvh([o for g, o in S_['lods'][0].items() if not g.startswith('Detail_')])
    col = _bvh([S_['collision_obj']]) if S_.get('collision_obj') else None
    hitz = lambda x, y, z=12., f=body: (lambda h: round(h[0].z, 3) if h else None)(f((x, y, z), (0, 0, -1)))
    m = VAR['m']
    # the L: the main ridge runs along x behind, the wing's ridge along y on the wing side
    main_ridge = [hitz(x, MYC) for x in (-3., 0., 3.)]
    wing_ridge = [hitz(mx(WXC), y) for y in (-3.8, -2.0)]
    check('l_shape_main_and_wing', all(main_ridge) and all(wing_ridge) and min(main_ridge) > max(wing_ridge) + .4 and hitz(mx(WXC - 1.6), -2.8, 5.) is not None,
          {'main_ridge_m': main_ridge, 'wing_ridge_m': wing_ridge, 'wing_side': 'left' if m > 0 else 'right'})
    # separate buildings: between the main eave and the wing's back gable a ray from above reaches the ground
    gap = hitz(mx(WX1 - .3), -.38)
    check('two_buildings_gap', gap is None or gap < .05, {'first_hit_from_above_m': gap, 'note': 'None: nothing of the asset between the main eave and the wing gable (open to the ground)'})
    # the 3 x 4 m patch: clear of anything over 0.3 m (bed soil and plants only), on the yard ground
    pts = [hitz(mx(PATCH[0] + (PATCH[1] - PATCH[0]) * i / 4), PATCH[2] + (PATCH[3] - PATCH[2]) * j / 5, 3.) for i in range(1, 4) for j in range(1, 5)]
    check('yard_patch_3x4_clear', all(p is not None and p < .35 for p in pts), {'patch_m': [PATCH[1] - PATCH[0], PATCH[3] - PATCH[2]], 'highest_m': max(p for p in pts if p is not None)})
    # R01 lines: nothing of the asset stands on the wall lines (rays along them at 0.5 m)
    along_lane = body((mx(WX1 + .4), R01_Y, .5), (m, 0, 0))
    along_side = body((mx(R01_X), R01_Y + .3, .5), (0, 1, 0))
    lane_ok = along_lane is None
    side_ok = along_side is None or along_side[0].y > PLAT_Y - .05
    check('r01_wall_lines_clear', lane_ok and side_ok, {'lane_line_y_m': R01_Y, 'side_line_x_m': mx(R01_X), 'side_first_hit_y_m': round(along_side[0].y, 3) if along_side else None})
    # chimney above the wing's ridge
    ch = hitz(mx(CHIMNEY[0]), CHIMNEY[1])
    check('chimney_above_wing_ridge', ch is not None and ch > max(wing_ridge) + .6, {'chimney_top_m': ch})
    out = {'main_ridge_m': main_ridge, 'wing_ridge_m': wing_ridge, 'chimney_top_m': ch}
    if col:
        yard_pt = col((mx(1.0), -2.5, 3.), (0, 0, -1))
        steps = col((0., PLAT_Y - .15, 3.), (0, 0, -1))
        house = col((0., -12., 1.5), (0, 1, 0))
        check('collision_houses_closed_yard_open', yard_pt is None and steps is not None and abs(steps[0].z - PL_M) < .02 and house is not None,
              {'yard_floor_hit': yard_pt is not None, 'top_step_m': round(steps[0].z, 3) if steps else None, 'from_lane_first_hit_y_m': round(house[0].y, 3) if house else None})
    return out
