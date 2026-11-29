"""VH06 single-room cottage with a lean-to woodshed (C's 11/28 A1 pack, batch A), on Josh's village-houses-b VH kit.

Three-view: art/references/VH06/VH06-cand-2.png (picked 91/100 in prompt.txt). Work pack size 6 x 5 x 5 m with the lean-to.
The walls, roof tiles, timber, stone and their weathering are the VL/VH ones (vl_mats, vh_wood, vl_roof / vh_roof, vh_court parts),
so the cottage sits with VL01-05 and VH01-03 without a seam in colour or age. Only the layout below is new.

Layout (metres; front = the long wall with the door and window, -Y): walls 4.8 (x) x 4.3 (y) on a 0.3 m rubble footing, wall plates
at 2.8 m, the VL pan-and-roll tile roof with its ridge along x (vh_roof curve, ridge about 3.8 m); v002 made the house longer, lower
and its roof gentler after concept 6, showed the gable timber frame and added a rubble chimney by the ridge. On one
gable end a single-slope lean-to 1.25 m deep on two posts with a plank roof and battens (as VH03's shed), split firewood stacked against
the gable under it, a chopping stump with an axe and a basket. The whole footprint (house + lean-to) is centred on the origin.
VH06_01: the lean-to on the east (+x) gable, as the three-view. VH06_02: mirrored (lean-to on the west), the door on the right of the
window, a bamboo drying pole under the lean-to eave. VH06_03: a kept house ('diligent' palette: freshly patched plaster, less moss),
the door in the middle, a small window in the gable away from the lean-to.
"""
import math, random
import bmesh
from mathutils import Vector
from ti_core import S, box, cyl, mesh, socket, xf, T, RZ
from cr_parts import rbox
import mk_mats as mm
import fr_parts as FP
import vl_mats
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
from vh_court import along, slab, window, plinth_rect, bamboo_basket

WT = .3
XH, YH = 2.4, 2.15                  # half outer sizes of the walls (v002: longer and shallower, as the concept-6 cottage)
PL, WTOP = .3, 2.8                  # footing top (= floor), top of the wall plates
LEAN = 1.25                         # lean-to depth from the gable face to its posts' outer edge
SH_HI, SH_LO = 2.4, 1.85           # lean-to roof top at the gable and at its outer edge
SY = 1.7                            # lean-to posts at y = +-SY
ROOF = dict(z0=2.75, rise=1.05, depth_front=2.62, depth_back=2.62, xh=2.63, lift_eave=.12, lift_end=.06)   # v002: a lower, gentler roof
CHIM = .62                          # chimney stack width

VARIANT = {
    'VH06_01': dict(side=1, cond='elderly', door=-1.35, window=.45, gable_win=False, pole=False),
    'VH06_02': dict(side=-1, cond='elderly', door=1.35, window=-.45, gable_win=False, pole=True),
    'VH06_03': dict(side=1, cond='diligent', door=0., window=1.4, gable_win=True, pole=False),
}
V = {}                              # the variant being built (set by build())


def HC():
    """x of the house centre: the house + lean-to footprint is centred on the origin."""
    return -V['side'] * (LEAN + .12 - .44) / 2


def palette_for(aid):
    def palette():
        cond = VARIANT[aid]['cond']
        P = vl_mats.palette(cond)
        vw.apply(P, cond)
        P['roof'] = RF.roof_material()
        cm = __import__('cr_mats')
        P['wall_stone'] = P['stone'] + [cm.stone('Dado_Stone_Warm', light=(.2, .19, .165), dark=(.085, .08, .07), ochre=(.24, .2, .14), moss=.8 if cond == 'elderly' else .4,
                                                  lichen=.6, crack=.6)]
        P['weave_basket'] = mm.weave('Basket_Weave', (.3, .22, .11), (.11, .078, .04), reed=.016, block=.03, plain=True, green_cast=.04, wobble=.004)
        P['hoop'] = mm.bamboo('Split_Bamboo_Hoop', green=(.08, .078, .05), straw=(.27, .22, .13))
        P['pole'] = mm.bamboo('Bamboo_Pole', green=(.09, .085, .045), straw=(.3, .23, .12))
        P['twine'] = mm.hemp('Hemp_Twine', (.18, .13, .065), twist=220.0)
        P['axe'] = vl_mats.iron('Axe_Iron')
        return P
    return palette


def under_world(wx, wy):
    """Underside of the roof boards above (wx, wy); the roof frame is T(HC, 0, 0), its ridge along x."""
    return VR.under(wx - HC(), wy)


def walls_spec():
    c = HC(); x0, x1 = c - XH, c + XH
    ops_front = [(V['door'], .95, PL, 2.15, 'door'), (V['window'], 1.05, 1.2, 2.25, 'window')]
    gable_ops = [(0., .5, 1.8, 2.3, 'window')]
    east_ops = gable_ops if (V['gable_win'] and V['side'] < 0) else []
    west_ops = gable_ops if (V['gable_win'] and V['side'] > 0) else []
    return {   # (origin, angle, length, openings (cx, w, sill, head, kind) in wall-local x, posts at the ends)
        'Front': ((c, -YH), 0., 2 * XH, ops_front, (1, 1)),
        'Rear': ((c, YH), math.pi, 2 * XH, [], (1, 1)),
        'East': ((x1, 0.), math.pi / 2, 2 * YH - 2 * WT - .02, east_ops, (0, 0)),
        'West': ((x0, 0.), -math.pi / 2, 2 * YH - 2 * WT - .02, west_ops, (0, 0)),
    }


def door_single(P, cx, w, head):
    """One plank leaf, closed, on a stone threshold; an iron ring pull."""
    for x in (cx - w / 2 - .055, cx + w / 2 + .055):
        box('Door_Jamb', (x, -.02, (PL - .01 + head) / 2), (.12, .18, head - PL + .01), P_['timber'], bevel=.012, seg=2, group='Wood', grain='z')
    rbox('Door_Threshold', (cx, .05, PL + .03), (w + .1, .2, .06), P_['stone'][1], r=.01, amp=.002, freq=3., hew=0, seed=7, div=.25, flat='zZ', group='Stone')
    rnd = random.Random(int(cx * 1000) + 23); hh = head - PL - .08
    vw.plank_leaf('Door_Leaf', cx, .1, PL + .06, w - .02, hh, .05, P_['door'], rnd, battens=(PL + .4, head - .4), nails=P_['iron'], uvw=1.4)
    from ti_core import torus
    zr = 1.25 + PL * .5
    cyl('Door_Ring_Plate', (cx + w / 2 - .14, .07, zr), .034, .01, P_['iron'], axis='y', verts=12, bevel=.002)
    torus('Door_Ring', (cx + w / 2 - .14, .058, zr - .036), .045, .0065, P_['iron'], rot=(math.pi / 2, 0, 0), major=16, minor=6)


P_ = {}


def walls(P, R):
    for wname, ((wx, wy), a, L, ops, posts) in walls_spec().items():
        long_wall = any(posts)
        with xf(T(wx, wy, 0) @ RZ(a)):
            slab(f'Wall_{wname}', L - .02, ops, PL - .02, WTOP - .14, .0, WT, P['plaster'], P['plaster_in'])
            box(f'Wall_Plate_{wname}', (0., .1, WTOP - .07), (L + (.14 if long_wall else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            box(f'Wall_Sill_Beam_{wname}', (0., -.06, PL + .05), (L - .02, .08, .1), P['timber'], bevel=.01, seg=2, group='Wood', grain='x', uvw=.6)
            blocked = [(cx - w / 2 - .08, cx + w / 2 + .08) for cx, w, sill, head, kind in ops if kind == 'door']
            z = PL; zs = []
            while z < PL + .55:
                h = R.uniform(.2, .27); zs.append((z, min(z + h, PL + .6))); z += h
            for c, (za, zb) in enumerate(zs):
                x = -L / 2 + .12 + (.16 if c % 2 else 0.)
                while x < L / 2 - .14:
                    Ls = min(R.uniform(.32, .62), L / 2 - .12 - x)
                    if Ls < .14: break
                    if not any(a_ < x + Ls / 2 < b_ for a_, b_ in blocked):
                        rbox(f'Dado_Stone_{wname}', (x + Ls / 2, -.04, (za + zb) / 2), (Ls - .02, .12, zb - za - .02), R.choice(P['wall_stone']),
                             r=.025, amp=.008, freq=2.4, hew=2, chips=1, seed=int(x * 50 + c * 7 + len(wname)), div=.3, group='Stone')
                    x += Ls
            for end, on in zip((-1, 1), posts):
                if on:
                    box(f'Wall_Post_{wname}', (end * (L / 2 - .1), .095, (PL - .02 + WTOP) / 2), (.22, .45, WTOP - PL + .02), P['timber'], bevel=.014, seg=2, group='Wood', grain='z')
            for cx, w, sill, head, kind in ops:
                box(f'Lintel_{wname}', (cx, -.03, head + .06), (w + .3, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                if kind == 'window': window(P, R, f'Window_{wname}_{cx:+.1f}', cx, sill, w, head - sill)
                else: door_single(P, cx, w, head)
            if long_wall:
                box(f'Wall_Mid_Rail_{wname}', (0., -.02, WTOP - .3), (L - .2, .12, .1), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
            else:   # the gables show their timber frame in the plaster (concept 6): two studs and a rail below the sill line
                for sx in (-1, 1):
                    box(f'Gable_Stud_{wname}', (sx * L * .27, -.035, (PL + .62 + WTOP - .14) / 2), (.15, .08, WTOP - .14 - PL - .62), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
                box(f'Gable_Rail_{wname}', (0., -.04, 1.62), (L - .1, .08, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')


def infill(P, name, p0, p1, z0, mat, n=16, inset=.08, t=.1):
    """Board or plaster infill from z0 up to the roof boards along p0 -> p1 (outer face on the right of p0 -> p1); as vh_lane.infill."""
    (ax, ay), (bx, by) = p0, p1
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L; nx, ny = uy, -ux
    Vv, F = [], []
    for q in range(n + 1):
        x, y = ax + (bx - ax) * q / n, ay + (by - ay) * q / n
        zt = under_world(x, y) + .005
        for s in (inset - t / 2, inset + t / 2):
            Vv.append((x - nx * s, y - ny * s, z0 - .01)); Vv.append((x - nx * s, y - ny * s, max(zt, z0 + .02)))
    for q in range(n):
        a = q * 4; b = a + 4
        F += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a + 1, b + 1, b + 3, a + 3), (a, a + 2, b + 2, b)]
    F += [(0, 1, 3, 2), (n * 4, n * 4 + 2, n * 4 + 3, n * 4 + 1)]
    o = mesh(name, Vv, F, mat, group='Wood' if mat is P['timber'] else 'Main', grain='x', uvw=.5)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o


def roof_fill(P):
    c = HC(); x0, x1 = c - XH, c + XH
    infill(P, 'Eave_Infill_Front', (x0 + .06, -YH), (x1 - .06, -YH), WTOP, P['timber'], n=24)
    infill(P, 'Eave_Infill_Rear', (x1 - .06, YH), (x0 + .06, YH), WTOP, P['timber'], n=24)
    infill(P, 'Gable_West', (x0, YH), (x0, -YH), WTOP - .012, P['plaster'], n=24, t=.16, inset=.1)
    infill(P, 'Gable_East', (x1, -YH), (x1, YH), WTOP - .012, P['plaster'], n=24, t=.16, inset=.1)
    for x in (x0 - .07, x1 + .07):
        zk = under_world(x, 0.) - .1
        box('Gable_King_Post', (x, 0., (WTOP + zk) / 2), (.08, .16, zk - WTOP), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
    for x in (x0 - .06, x1 + .06):
        RF.sweep_box('Gable_Rake', [(x, y, under_world(x, y) - .001) for y in [-YH + 2 * YH * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def footing(P, R):
    c = HC()
    plinth_rect(P, R, 'Footing', c - XH - .15, c + XH + .15, -YH - .15, YH + .15, PL, 'FBLR')
    rbox('Door_Step', (c + V['door'], -YH - .15 - .17, PL / 4), (1.1, .34, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=330, div=.25,
         flat='zZ', group='Stone')


def shed_z(ly):
    return SH_HI + (SH_LO - SH_HI) * ly / LEAN


def shed(P, R):
    """The lean-to in a local frame: local y = 0 at the gable's outer face, +y away from the house; local x along the gable."""
    s = V['side']; c = HC(); xg = c + s * (XH + .15)            # outside the footing
    with xf(T(xg, 0., 0.) @ RZ(-s * math.pi / 2)):
        slope = math.atan2(SH_HI - SH_LO, LEAN)
        under = lambda y: shed_z(y) - .034
        yp = LEAN - .12
        box('Shed_Floor', (0., yp / 2, .01), (2 * SY + .1, yp + .1, .02), P['earth'], bevel=0., uvw=.3)
        for x in (-SY, SY):
            rbox('Shed_Post_Pad', (x, yp, .05), (.24, .24, .1), P['stone'][1], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=int(x * 10) + 500, div=.25, flat='zZ', group='Stone')
            box('Shed_Post', (x, yp, (.1 + under(yp) - .14) / 2), (.13, .13, under(yp) - .14 - .1), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
        box('Shed_Beam', (0., yp, under(yp) - .07), (2 * SY + .3, .14, .14), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
        box('Shed_Ledger', (0., -.075 + .0, under(.0) - .07), (2 * SY + .3, .14, .14), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
        L = (LEAN + .15) / math.cos(slope); ym = LEAN / 2 + .02
        for x in (-SY, -.6, .6, SY):
            box('Shed_Rafter', (x, ym, under(ym) - .05), (.09, L, .1), P['timber'], bevel=.008, seg=2, rot=(-slope, 0, 0), group='Wood', grain='y')
        nb = 15; W = 2 * SY + .4
        for i in range(nb):
            x = -W / 2 + W * (i + .5) / nb
            box('Shed_Roof_Board', (x + R.uniform(-.004, .004), ym, shed_z(ym) - .02), (W / nb - .012, L + R.uniform(-.03, .03), .025), P['boards'], bevel=.003, seg=1,
                rot=(-slope, 0, 0), group='Wood', grain='y')
        for i in range(1, nb):
            x = -W / 2 + W * i / nb
            box('Shed_Roof_Batten', (x, ym, shed_z(ym) + .002), (.05, L - .04, .022), P['timber'], bevel=.004, seg=1, rot=(-slope, 0, 0), group='Wood', grain='y', detail=1)
        # split firewood against the gable, ends facing out (+y), 0.55 m deep, up to 1.35 m; a stump with an axe and a basket at the ends
        with xf(T(0., .03, 0.) @ RZ(math.pi)):
            vw.stack('Shed_Firewood', -1.05, 1.05, -.02, 0., .02, 1.35, P['firewood'], R, L=.58, stagger=True, cut=.015, uvw=1.5)
        cyl('Chopping_Stump', (-1.3, .8, .21), .2, .42, P['firewood'], verts=16, bevel=.01, group='Wood', grain='z')
        along('Axe_Haft', (-1.3 + .05, .8, .43), (-1.3 + .25, .73, .95), .016, P['plank'], verts=8, group='Wood', grain='z')
        box('Axe_Head', (-1.3 + .02, .81, .45), (.16, .025, .09), P['axe'], bevel=.004, seg=1, rot=(0, math.radians(-28), 0), group='Main', grain='x')
        bamboo_basket(P, 'Basket_0', (1.32, .62, 0.), s=.9)
        if V['pole']:
            along('Drying_Pole', (-SY - .1, yp + .02, 1.82), (SY + .1, yp + .02, 1.82), .022, P['pole'], verts=8, group='Main', grain='x')
            for x in (-SY, SY):
                along('Pole_Hook', (x, yp, 1.88), (x, yp + .02, 1.8), .01, P['twine'], verts=6, group='Main', grain='z', detail=1)


def chimney(P, R):
    """A rubble stone chimney through the rear slope by the ridge, at the end away from the lean-to (concept 6); a slab hood on four
    little piers. The core starts under the roof (hidden), the dressed stones only where they show above the tiles."""
    c = HC(); xc = c - V['side'] * (XH - .55); yc = .2; z_top = 4.7; w = CHIM
    zlo = VR.under(xc - c, yc + w / 2) - .05
    box('Chimney_Core', (xc, yc, (WTOP - .1 + z_top) / 2), (w - .06, w - .06, z_top - WTOP + .1), P['mortar'], bevel=.01, seg=1, group='Stone', grain='z', uvw=.3)
    for f in range(4):
        with xf(T(xc, yc, 0.) @ RZ(f * math.pi / 2)):
            z = zlo; c_ = 0
            while z < z_top - .1:
                h = min(R.uniform(.16, .23), z_top - z); x = -w / 2 - (.03 if (c_ + f) % 2 else -.02)
                while x < w / 2 - .02:
                    Ls = min(R.uniform(.19, .33), w / 2 + .03 - x)
                    if Ls < .08: break
                    rbox('Chimney_Stone', (x + Ls / 2, -w / 2 + .05, z + h / 2), (Ls - .015, .14, h - .015), R.choice(P['stone']), r=.02, amp=.006, freq=2.6,
                         hew=1, chips=1, seed=R.randrange(9999), div=.25, group='Stone')
                    x += Ls
                z += h; c_ += 1
    rbox('Chimney_Cap', (xc, yc, z_top + .03), (w + .14, w + .14, .07), P['stone'][0], r=.015, amp=.004, freq=3., hew=1, chips=1, seed=611, div=.25, flat='zZ', group='Stone')
    for sx in (-1, 1):
        for sy in (-1, 1):
            rbox('Chimney_Pier', (xc + sx * (w / 2 - .06), yc + sy * (w / 2 - .06), z_top + .14), (.12, .12, .15), R.choice(P['stone']), r=.012, amp=.003, freq=3.,
                 hew=1, seed=620 + sx + 3 * sy, div=.2, flat='zZ', group='Stone')
    rbox('Chimney_Hood', (xc, yc, z_top + .25), (w + .06, w + .06, .07), P['stone'][0], r=.015, amp=.004, freq=3., hew=1, chips=1, seed=631, div=.25, flat='zZ', group='Stone')


def growth(P, R):
    c = HC()
    for _ in range(30):
        side = R.random()
        if side < .35: x, y = R.uniform(c - XH, c + XH), -YH - .3
        elif side < .6: x, y = R.uniform(c - XH, c + XH), YH + .3
        else: x, y = c - V['side'] * (XH + .3), R.uniform(-YH, YH)
        if abs(x - c - V['door']) < .8 and y < 0: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    Vv, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(Vv, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    c = HC(); s = V['side']
    prism(c - XH - .15, c + XH + .15, -YH - .15, YH + .15, 0., WTOP)            # the house on its footing, door closed
    d = c + V['door']; prism(d - .55, d + .55, -YH - .49, -YH - .15, 0., PL / 2)  # the door step
    xg = c + s * (XH + .15)
    a, b = sorted((xg, xg + s * .65))
    prism(a, b, -1.1, 1.1, 0., 1.35)                                            # firewood stack against the gable
    for y in (-SY, SY):
        xp = xg + s * (LEAN - .12); prism(xp - .08, xp + .08, y - .08, y + .08, 0., SH_LO)   # lean-to posts
    return Vv, F


def build_for(aid):
    def build(P):
        V.clear(); V.update(VARIANT[aid]); P_.clear(); P_.update(P)
        R = random.Random(aid)
        VR.configure(**ROOF)
        footing(P, R); walls(P, R); roof_fill(P)
        def cell(kind, side, x, k, r):
            if V['cond'] == 'elderly':          # v002: moss on both slopes, heavier at the lower courses (concept 6)
                if k < 7 and r < (.45 if side == 1 else .32) * (1.2 - k / 10): return 2 + (4 if kind == 'roll' else 0)
                if r > .93: return 3 + (4 if kind == 'roll' else 0)
                return (0 if r < .6 else 1) + (4 if kind == 'roll' else 0)
            if r > .82: return 3 + (4 if kind == 'roll' else 0)                     # a kept house: some new tiles, little moss
            if side == 1 and k < 2 and r < .15: return 2 + (4 if kind == 'roll' else 0)
            return (0 if r < .7 else 1) + (4 if kind == 'roll' else 0)
        with xf(T(HC(), 0., 0.)):
            VR.build(P, cell=cell)
        shed(P, R); chimney(P, R); growth(P, R)
        c = HC()
        socket('Socket_Door', (c + V['door'], -YH, PL), rot=(0, 0, math.pi))
        socket('Socket_Shed', (c + V['side'] * (XH + .15 + LEAN / 2), 0., .02))
        S['collision_mesh'] = collision()
        S['prop'] = dict(kind='vh06')
        __import__('vl_house').occluded_uvw()
    return build


NOTE = {
    'VH06_01': ('披簷柴屋小屋（三視圖 VH06-cand-2，v002 照概念圖 6 改比例）：單間白灰牆小屋，牆 4.8 × 4.3 m、牆頂 2.8 m，坐在 0.3 m 亂石基上，屋脊順著長向、屋面平緩（正脊約 3.8 m），'
                'VL 的筒瓦與板瓦、屋脊兩端低調起翹、苔多。山牆露出木構（兩根立柱一道橫枋），沒有披簷那頭屋脊旁一座亂石煙囪（石板帽）。'
                '正面一扇木板門（石門檻、門前踏石）和一扇大格窗。東側山牆外一道 1.25 m 深的單坡木板披簷，兩根木柱，簷下靠山牆堆劈柴，'
                '一邊劈柴墩插著斧頭、一邊竹簍。牆、瓦、木、石的顏色和舊化用 Josh 的 VL／VH 民居材質（老人家：舊木、補過的灰泥、石腳長苔）。'
                '碰撞：屋子連石基（門關著）、門前踏石、柴堆、披簷兩根柱。'),
    'VH06_02': ('披簷柴屋小屋第二種：VH06_01 左右對調，披簷在西側山牆、煙囪在東頭（和概念圖 6 同方向），門在窗的右邊，披簷口下多一根晾衣竹竿。其餘同 VH06_01。'),
    'VH06_03': ('披簷柴屋小屋第三種：有人勤快打理的一間（VL 的「diligent」材質：灰泥補過較新、青苔少、有幾片新瓦），門在正中，'
                '沒有披簷的那面山牆開一扇小窗。其餘同 VH06_01。'),
}
NAME = {'VH06_01': 'VH06_01_WoodshedCottage', 'VH06_02': 'VH06_02_WoodshedCottageMirror', 'VH06_03': 'VH06_03_WoodshedCottageKept'}


def register(ASSETS):
    for vid, aid in NAME.items():
        ASSETS[aid] = dict(
            zh='披簷柴屋小屋', kind='vh06', palette=palette_for(vid), build=build_for(vid), limit=(7.0, 5.45, 5.1), tex=2048, ver='v002',
            ref='VH06/VH06-cand-2', slot='A1_QingxiVillage_House', minTier='standard', clamp_max=.03, uv_shape='CONVEX',
            atlases={'Main': ['Main', 'Detail_Small'], 'Stone': ['Stone'], 'Wood': ['Wood']},
            origin='centre of the footprint (house + lean-to) at ground level, front (door and window) -Y',
            method=('procedural mesh construction (art/source/a1-pavilion-cottage-c/vh06.py on the village-houses-b VH kit: vh_court walls and windows, '
                    'vh_roof tiles, vh_wood timber and firewood); procedural shaders baked to three 2048 atlases (Main, Stone, Wood); '
                    'roof tiles on the shared 1024 VL tile texture (VL_Shared)'),
            based_on='three-view VH06-cand-2 and the work pack sizes; materials, tile cells and part builders from art/source/village-houses-b/ (Josh)',
            note=NOTE[vid])
