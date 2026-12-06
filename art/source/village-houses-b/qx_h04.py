"""H04, the L-shaped house behind the big tree (work pack 2026-12-01 B-150h, batch B sample). Lot 10 x 7 m at (-9.68, 19.21), front -Y.

A main house across the back (ridge along x) and a lower wing on the left coming forward (ridge along y); the wing's roof tucks under the
main eave and its ridge runs into the main slope in a short valley. Concept: P3 (front right) shows a dry-stone terrace with steps and a
row of jars, a dark timber bay with chilli strings and corn under the eave; P1 (front) the corn; the pack's text gives the rest (N1: one
storey, corn and chillies by a window, a firewood rack and a small open shed at the side). The boxes of N1 and K4 fall on other buildings.
Roof joinery qx_roof.py, parts and materials qx_house.py (H08); the two-roof cut follows vh_court.py (VH02).
"""
import math, random, re
import bpy, bmesh
from mathutils import Vector
from ti_core import S, box, cyl, mesh, socket, xf, T, RZ, lathe, torus
from cr_parts import rbox
import fr_parts as FP
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import yp_strings as YS
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -4.2, 2.9, -.35, 2.45            # main walls' outer faces
MXC, MYC, PL, WTOP = -.65, 1.04, .5, 3.3
W0, W1, WF = -4.2, -1.6, -2.95                    # wing walls
SX, SYC, PL_S, WTOP_S = -2.9, -1.4, .25, 2.6
MAIN = dict(z0=3.1, rise=1.5, depth_front=2.39, depth_back=2.39, xh=3.75, lift_eave=.1, lift_end=.02)
SIDE = dict(z0=2.45, rise=1.25, depth_front=1.95, depth_back=1.95, xh=1.55, lift_eave=.1, lift_end=.02)
TER = (-1.45, 3.05, -1.6)                         # terrace x0, x1, front edge
BAY = (.15, 2.4, PL + 2.4)                        # timber bay: centre, width, head
DOOR_X, DOOR_W = .75, 1.1
STEP_W = 1.6
SHX, SHE, SHT, SHL, SHY = 4.4, 4.7, 2.62, 2.1, (-.25, 2.35)      # east shed: posts' x, eave x, top at the gable, top at the eave, y
PX0, PX1, PYE, PZT, PZE, PYP = 1.64, 2.84, -1.98, 2.84, 2.34, -1.5     # tiled porch right of the steps (P3): x, eave y, top at the wall, top at the eave, posts' y
R_ = {}


def local(n, x, y): return (x - MXC, y - MYC) if n == 'main' else (y - SYC, SX - x)
def world(n, lx, ly): return (lx + MXC, ly + MYC) if n == 'main' else (SX - ly, SYC + lx)


def curve(n, x, y, reach=0.):
    r = R_[n]; lx, ly = local(n, x, y); D = r['D']
    if abs(lx) > r['xe'] or abs(ly) > D + reach: return None
    return r['z'](lx, min(1., abs(ly) / D))


def under(n, x, y):
    z = curve(n, x, y)
    return None if z is None else z + RF.UNDER_TOP - RF.UNDER_T


def covered(n, x, y, z, m=0.):
    """(x, y, z) of roof n lies under the other roof and goes. The wing's roof runs on under the main eave and stops inside the main wall."""
    if n == 'side':
        if y < YF + .05: return False
        zo = curve('main', x, y)
    else:
        if y > YF + 1.2: return False
        zo = curve('side', x, y, .1)
    return zo is not None and z + m < zo


def clip(parts, n):
    """Rafters, fascia, drips, verge and ridge pieces that lie under the other roof go: small loose pieces whole, long ones face by face."""
    for o in list(parts):
        if o.name.startswith(('Roof_Tiles', 'Roof_Boards')): continue
        M = o.matrix_world.copy(); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bad = {f.index for f in bm.faces if all(covered(n, *(M @ v.co), .02) for v in f.verts)}
        if len(bad) == len(bm.faces): S['parts'].remove(o); bm.free(); bpy.data.objects.remove(o, do_unlink=True); continue
        if bad:
            seen = set(); kill = []
            for f in bm.faces:
                if f.index in seen: continue
                isl, st = [], [f]; seen.add(f.index)
                while st:
                    a = st.pop(); isl.append(a)
                    for e in a.edges:
                        for b in e.link_faces:
                            if b.index not in seen: seen.add(b.index); st.append(b)
                gone = [a for a in isl if a.index in bad]
                if len(gone) == len(isl) or len(isl) > 40: kill += gone
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data)
        bm.free()


def roof(P, n, cell, R):
    r = R_[n]
    def hole(side, x, k):
        return all(covered(n, *world(n, x + dx, side * t * r['D']), r['z'](x + dx, t), .03) for t in RF.course_t(k) for dx in (-.12, .12))
    def cut(side, x, t):
        return covered(n, *world(n, x, side * t * r['D']), r['z'](x, t), .02)
    n0 = len(S['parts'])
    for side in (-1, 1):
        RF.tiles(P, side, hole=hole, cell=cell); VR.underlay(P, side, cut=cut); QR.eave(P, side)
    VR.barge_boards(P); QR.verge(P); QR.ridge(P, R)
    for sx in (-1, 1):
        if n == 'side' and sx > 0: continue
        x = sx * (abs(VR.CFG['x0']) + .182)
        QR.extrude_profile('Gable_Pendant', [(-.14, 0.), (-.15, -.16), (-.08, -.2), (-.1, -.3), (0., -.42), (.1, -.3), (.08, -.2), (.15, -.16), (.14, 0.)], .035, P['timber'],
                           plane='yz', p=(x, 0., VR.z(x, 0.) - .02), bevel=.004, group='Wood', grain='z')
    bpy.context.view_layer.update()
    if n == 'side':                      # no raised ridge end inside the main slope
        for o in [o for o in S['parts'][n0:] if o.name.startswith('Ridge_End') and (o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)).y > YF]:
            S['parts'].remove(o); bpy.data.objects.remove(o, do_unlink=True)
    clip(S['parts'][n0:], n)


def valley(P):
    for s, nm in ((1, 'West'), (-1, 'East')):
        pts = []; y = MYC - MAIN['depth_front'] + .02
        while y < .6:
            f = lambda l: curve('side', SX - s * l, y) - (curve('main', SX - s * l, y) or -9)
            lo, hi = 0., R_['side']['D'] - .01
            if curve('side', SX, y) is None or f(lo) < 0: break
            if f(hi) < 0:
                for _ in range(40):
                    m = (lo + hi) / 2
                    if f(m) > 0: lo = m
                    else: hi = m
                x = SX - s * lo; pts.append((x, y, curve('side', x, y) + .035))
            y += .08
        if len(pts) > 2:
            RF.sweep_box(f'Valley_Gutter_{nm}', pts, .24, .06, P['ridge_tile'], up=(0, 0, 1), grain='y', group='Stone')
        S[f'valley_{nm}'] = len(pts)


# ------------------------------------------------------------------ walls: (centre, angle, length, openings, long, floor, top, foot spans (local), foot z0)
def walls_spec():
    f = lambda x: x - MXC
    return {
        'Front': ((MXC, YF), 0., X1 - X0, [(f(BAY[0]), BAY[1], PL, BAY[2], 'bay'), (f(2.1), .85, PL + .85, PL + 1.95, 'window')], 1, PL, WTOP,
                  [(f(-1.5), f(BAY[0] - BAY[1] / 2 - .1)), (f(BAY[0] + BAY[1] / 2 + .1), f(X1) - .1)], PL - .02),
        'Back': ((MXC, YB), math.pi, X1 - X0, [(-f(-2.5), .9, PL + .75, PL + 1.75, 'window'), (-f(.6), 1.1, PL + .7, PL + 1.8, 'window')], 1, PL, WTOP, [(-3.45, 3.45)], 0.),
        'East': ((X1, MYC), math.pi / 2, YB - YF - 2 * WT - .02, [], 0, PL, WTOP, [(-1.3, 1.3)], 0.),
        'West': ((X0, MYC), -math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, PL + 1., PL + 1.75, 'window')], 0, PL, WTOP, [(-1.3, 1.4)], 0.),
        'W_Yard': ((W1, (WF + YF) / 2), math.pi / 2, YF - WF, [(-.25, .85, PL_S, 2.2, 'door')], 1, PL_S, WTOP_S, [(-1.2, -.8), (.3, 1.3)], 0.),
        'W_Outer': ((W0, (WF + YF) / 2), -math.pi / 2, YF - WF, [(.1, .6, 1.35, 2.0, 'window')], 1, PL_S, WTOP_S, [(-1.3, 1.2)], 0.),
        'W_Front': ((SX, WF), 0., W1 - W0 - 2 * WT - .02, [(0., 1., 1.15, 2.1, 'window')], 0, PL_S, WTOP_S, [(-1.2, 1.2)], 0.),
    }


def bay(P, R, cx):
    """Timber bay in the front wall: posts, a boarded panel with the chillies left, a pair of plank leaves right, a lattice transom over."""
    w, head = BAY[1], BAY[2]; a, b = cx - w / 2, cx + w / 2; dx = cx + DOOR_X - BAY[0]; d0 = dx - DOOR_W / 2 - .06
    zt = PL + 2.0
    for x in (a + .07, d0, b - .07):
        box('Bay_Post', (x, .0, (PL + head) / 2), (.14, .24, head - PL), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
    for z, h in ((head - .06, .14), (zt, .1), (PL + .05, .1)):
        box('Bay_Rail', (cx, .0, z), (w, .2, h), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    x = a + .14; n = 5; pw = (d0 - .07 - x) / n
    for i in range(n):
        box('Bay_Board', (x + pw * (i + .5), .03 + .006 * (i % 2), (PL + .1 + zt) / 2), (pw - .008, .04, zt - PL - .14), P['door'], bevel=.004, seg=1, group='Wood', grain='z')
    box('Bay_Board_Rail', ((x + d0) / 2, .0, PL + .95), (d0 - x, .07, .1), P['timber'], bevel=.006, seg=1, group='Wood', grain='x')
    for s in (-1, 1):
        vw.plank_leaf('Door_Leaf', dx + s * DOOR_W / 4 + .01, .06, PL + .1, DOOR_W / 2 - .02, zt - PL - .16, .05, P['door'], R, battens=(PL + .5, zt - .4), nails=P['iron'], uvw=1.4)
        torus('Door_Ring', (dx + s * .08, .02, PL + 1.0), .045, .0065, P['iron'], rot=(math.pi / 2, 0, 0), major=14, minor=5, detail=1)
    box('Bay_Back', (cx, .13, (PL + zt) / 2 + .02), (w - .04, .03, zt - PL), P['boards'], bevel=0., group='Wood', grain='z')      # no daylight through the joints
    z0, z1 = zt + .05, head - .13
    for i in range(1, 16):
        box('Transom_Bar', (a + w * i / 16, .0, (z0 + z1) / 2), (.022, .035, z1 - z0), P['timber'], bevel=0., group='Wood', grain='z', detail=1)
    box('Transom_Mid', (cx, .0, (z0 + z1) / 2), (w - .1, .035, .022), P['timber'], bevel=0., group='Wood', grain='x', detail=1)
    Q.sheet('Transom_Paper', 4, 2, lambda u, v: (a + w * u, .04, z0 + (z1 - z0) * v), P['paper'], solid=.003, grain='x')


def corner_stone(p, s, mat, R, chip=True):
    """A field stone worn round, like the foot's stones (the panel's shoulders), not a sawn block: a cube grid pulled to a superellipsoid;
    chip (2026-12-05, the round stone read as plastic): two to four flat knapped facets sliced off its faces, ridges kept sharp."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    ph = [R.uniform(0, 6.28) for _ in range(6)]; tw = R.uniform(-.07, .07); tz = R.uniform(-.05, .05)
    for v in bm.verts:
        q = Vector([math.sin(c * math.pi / 2) if abs(c) < .99 else c for c in v.co]); n = (abs(q.x) ** 5 + abs(q.y) ** 5 + abs(q.z) ** 6) ** .2
        d = q / n * (1. + .035 * math.sin(2.3 * q.x + ph[0]) * math.sin(2.1 * q.y + ph[1]) + .03 * math.sin(3.1 * q.z + 1.7 * q.x + ph[2]) + .02 * math.sin(4.1 * q.y + ph[3]))
        v.co = Vector((d.x * s[0] / 2, d.y * s[1] / 2, d.z * s[2] / 2 + tz * d.x * s[0]))
        v.co.x += tw * d.y * s[1]
    if chip:
        for _ in range(R.randint(2, 4)):
            a = R.uniform(0, 6.28); n = Vector((math.cos(a), math.sin(a), R.uniform(-.25, .6))).normalized()
            ext = abs(n.x) * s[0] / 2 + abs(n.y) * s[1] / 2 + abs(n.z) * s[2] / 2; d = ext * R.uniform(.9, .97)
            for v in bm.verts:
                k = v.co.dot(n) - d
                if k > 0: v.co -= n * k
    if p[2] - s[2] / 2 < .02:
        for v in bm.verts: v.co.z = max(v.co.z, -p[2] + .004)
    bm.verts.index_update(); V = [tuple(v.co + Vector(p)) for v in bm.verts]; F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    o = mesh('Corner_Quoin', V, F, mat, smooth=True, grain='x', group='Stone')
    if chip: __import__('qx_rubble').sharpen(o, 38.)


def walls(P, R):
    for name, (c, ang, L, ops, lng, fl, top, spans, fz) in walls_spec().items():
        with xf(T(c[0], c[1], 0.) @ RZ(ang)):
            slab(f'Wall_{name}', L - .02 if lng else L + 2 * WT + .016, ops, fl - .02, top - (.14 if lng else 0.), 0., WT, P['plaster'], P['plaster_in'])
            box(f'Wall_Plate_{name}', (0., .1 if lng else .17, top - .07), (L + (.14 if lng else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            tz = Q.FOOT_TOP + fz * .6
            for i, (a, b) in enumerate(spans):
                ph = R.uniform(0, 6.28)
                keep = lambda x, z: not any(abs(x - cx) < w / 2 + .2 and z > sill - .15 for cx, w, sill, hd, k in ops) and (z < tz - .1 or z < tz + .05 * math.sin(x * 2.3 + ph))
                QB.bed(f'Foot_Bed_{name}_{i}', a, b, fz, tz - .1, P['mortar'], Q.foot_proud)
                QB.panel(f'Foot_Stone_{name}_{i}', R, a, b, fz, tz + .2, P['wall_stone'], Q.foot_proud, keep=keep)
            for cx, w, sill, hd, kind in ops:
                if kind == 'window': Q.lattice_window(P, R, f'Window_{name}_{cx:+.1f}', cx, sill, w, hd - sill)
                elif kind == 'bay': bay(P, R, cx)
                else:
                    Q.PL = fl
                    box(f'Lintel_{name}', (cx, -.03, hd + .06), (w + .34, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                    Q.door1(P, R, cx, w, hd)
    box('Wing_Junction_Post', (X0 - .03, YF, (.9 + WTOP_S) / 2), (.12, .15, WTOP_S - .9), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
    k = 0
    for cx, cy, sx, sy, z in ((X1, YF, 1, -1, PL), (X1, YB, 1, 1, 0.), (X0, YB, -1, 1, 0.), (W0, WF, -1, -1, 0.), (W1, WF, 1, -1, 0.)):
        top = R.uniform(1.0, 1.5); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.13, .29); a, b = R.uniform(.3, .5), R.uniform(.2, .3)
            if z > Q.FOOT_TOP: a *= 1.05; b *= 1.15
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < Q.FOOT_TOP - .05 else R.uniform(.014, .02)
            corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(900 + k))
            k += 1; z += h; turn = 1 - turn


def roof_fill(P):
    for nm, rf, p0, p1, z0, mat, t in (
            ('Eave_Infill_Front', 'main', (X0 + .06, YF), (X1 - .06, YF), WTOP, 'timber', .1), ('Eave_Infill_Back', 'main', (X1 - .06, YB), (X0 + .06, YB), WTOP, 'timber', .1),
            ('Gable_East', 'main', (X1, YF), (X1, YB), WTOP + .0098, 'plaster', .16), ('Gable_West', 'main', (X0, YB), (X0, YF), WTOP + .0098, 'plaster', .16),
            ('Eave_Infill_W_Yard', 'side', (W1, WF + .06), (W1, YF - .02), WTOP_S, 'timber', .1), ('Eave_Infill_W_Outer', 'side', (W0, YF - .02), (W0, WF + .06), WTOP_S, 'timber', .1),
            ('Gable_W_Front', 'side', (W0, WF), (W1, WF), WTOP_S + .0098, 'plaster', .16)):
        Q.infill(P, nm, p0, p1, z0, P[mat], n=24, t=t, top=lambda x, y, rf=rf, z0=z0: under(rf, x, y) or z0)
    for x, sx in ((X1, 1), (X0, -1)):
        for y in (MYC, MYC - .9, MYC + .9):
            box('Purlin_End', (x + sx * .09, y, under('main', x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under('main', x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')
    for x in (SX, SX - .8, SX + .8):
        box('Purlin_End', (x, WF - .09, under('side', x, WF) - .18), (.16, .3, .17), P['timber'], bevel=.014, seg=2, group='Wood', grain='y')
    RF.sweep_box('Gable_Rake', [(x, WF - .06, under('side', x, WF) - .001) for x in [W0 + (W1 - W0) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='x')


# ------------------------------------------------------------------ terrace, steps, plinth cores
def terrace(P, R):
    x0, x1, yf = TER
    box('Main_Core', (MXC, MYC, PL / 2 - .02), (X1 - X0 - .06, YB - YF - .06, PL - .04), P['mortar'], bevel=0., uvw=.12)
    box('Wing_Core', (SX, (WF + YF) / 2, PL_S / 2 - .02), (W1 - W0 - .06, YF - WF - .06, PL_S - .04), P['mortar'], bevel=0., uvw=.12)
    box('Terrace_Core', ((x0 + x1) / 2, (yf + YF) / 2 + .03, PL / 2 - .05), (x1 - x0 - .1, YF - yf - .1, PL - .1), P['mortar'], bevel=0., uvw=.15)
    pr = lambda z: .05 - .04 * z
    s0, s1 = DOOR_X - STEP_W / 2, DOOR_X + STEP_W / 2
    with xf(T(0., yf + .08, 0.)):
        QB.bed('Terrace_Bed', x0, x1, 0., PL - .08, P['mortar'], pr)
        for i, (a, b) in enumerate(((x0, s0), (s1, x1))): QB.panel(f'Terrace_Stone_{i}', R, a, b, 0., PL - .07, P['wall_stone'], pr, size=(.42, .2))
    with xf(T(x1 - .08, 0., 0.) @ RZ(math.pi / 2)):
        QB.bed('Terrace_End_Bed', yf + .08, YF, 0., PL - .08, P['mortar'], pr)
        QB.panel('Terrace_End_Stone', R, yf + .08, YF, 0., PL - .07, P['wall_stone'], pr, size=(.42, .2))
    for j, (ya, yb) in enumerate(((yf - .03, yf + .42), (yf + .43, yf + .84), (yf + .85, YF + .1))):       # flags: a kerb course with its lip out, two courses behind
        x = x0
        while x < x1 - .05:
            L = min(R.uniform(.5, .95), x1 + .02 - x)
            if x1 + .02 - x - L < .3: L = x1 + .02 - x
            rbox('Terrace_Flag', (x + L / 2, (ya + yb) / 2, PL - .045), (L - .015, yb - ya - .01, .09), R.choice(P['wall_stone']), r=.02, amp=.006, freq=3., hew=1, chips=1,
                 seed=200 + int(x * 10) + j * 50, div=.25, flat='zZ', group='Stone')
            x += L
    for j in range(3):
        h = PL * (j + 1) / 4
        c = (.58, .4, .5)[j] * STEP_W; e = STEP_W / 2 + (.03, -.01, .0)[j]
        for half, (xa, xb) in ((0, (-e, c - STEP_W / 2)), (1, (c - STEP_W / 2, e))):
            rbox('Step', (DOOR_X + (xa + xb) / 2, yf - .32 * (3 - j) + .15, h / 2), (xb - xa - .014, .36, h), R.choice(P['wall_stone']),
                 r=.03, amp=.008, freq=3., hew=1, chips=1, seed=300 + j * 2 + half, div=.25, flat='zZ', group='Stone')
    rbox('Wing_Step', (W1 + .33, -1.9, PL_S / 4), (.42, 1.05, PL_S / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=330, div=.25, flat='zZ', group='Stone')


# ------------------------------------------------------------------ dried things
def chilli_string(P, top, L, R):
    x, y, z = top
    along('Chili_Cord', (x, y, z), (x, y, z - L), .005, P['twine'], verts=4, group='Main', detail=1)
    for part in range(3):
        V, F = [], []
        for q in range(16):
            i_ = q * 3 + part; t = .1 + .9 * i_ / 48; a = i_ * 2.39996; ln = R.uniform(.105, .15); r = R.uniform(.015, .02)
            o = Vector((math.cos(a), math.sin(a), 0.)); c = Vector((x, y, z - L * t)) + o * .012
            d = (o * R.uniform(.5, .9) + Vector((0, 0, -1))).normalized(); s = d.cross(o).normalized(); n = s.cross(d); b = len(V)
            for u, k in ((0., .7), (.35, 1.), (.75, .55)):
                p = c + d * ln * u - o * (.25 * ln * u * u)
                for i in range(5): V.append(tuple(p + (s * math.cos(i * 1.2566) + n * math.sin(i * 1.2566)) * r * k))
            V.append(tuple(c + d * ln - o * .25 * ln))
            F.append(tuple(b + i for i in reversed(range(5))))
            for j in range(2):
                for i in range(5): F.append((b + j * 5 + i, b + j * 5 + (i + 1) % 5, b + j * 5 + 5 + (i + 1) % 5, b + j * 5 + 5 + i))
            for i in range(5): F.append((b + 10 + i, b + 10 + (i + 1) % 5, b + 15))
        o = mesh(f'Chili_{part}', V, F, P['chili'][part], smooth=True, group='Main', grain='z', detail=1, uvw=.5)
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()


def corn_bunch(P, top, R, n=3):
    x, y, z = top
    along('Corn_Cord', (x, y, z + .02), (x, y, z - .09), .006, P['twine'], verts=4, group='Main', detail=1)
    for k in range(n):
        a = k * math.tau / n + R.uniform(0, 1.); L = R.uniform(.25, .31); r = R.uniform(.034, .041); ox, oy = math.cos(a) * .036, math.sin(a) * .036
        lathe('Corn_Ear', [(0., 0.), (r * .7, -.004), (r, -L * .2), (r * .96, -L * .6), (r * .62, -L * .9), (0., -L)], (x + ox, y + oy, z - .1), P['corn'], seg=10, uvw=.9, detail=1)
        V, F = [], []
        for j in range(3):
            b = a + (j - 1) * 1.3; d = Vector((math.cos(b), math.sin(b), 0.)); s = Vector((-d.y, d.x, 0.)); q = len(V); p0 = Vector((x, y, z - .02))
            V += [tuple(p0 - s * .006), tuple(p0 + s * .006), tuple(p0 + d * .045 + s * .02 + Vector((0, 0, -.08))), tuple(p0 + d * .045 - s * .02 + Vector((0, 0, -.08))),
                  tuple(p0 + d * .09 + Vector((0, 0, R.uniform(-.16, -.1))))]
            F += [(q, q + 1, q + 2, q + 3), (q + 3, q + 2, q + 4)]
        mesh('Corn_Husk', V, F, P['husk'], group='Main', detail=1, grain='z', solid=.002, uvw=.5)


def dried(P, R):
    z = 2.78; y = -1.0                                  # one bamboo pole under the front eave: chillies left, corn right (cand-2)
    along('Corn_Pole', (-.95, y, z), (1.5, y, z), .022, P['pole'], verts=8, group='Main', grain='x')
    for x in (-.8, .35, 1.35): along('Corn_Pole_Tie', (x, y, z), (x, y, under('main', x, y)), .008, P['twine'], verts=5, group='Main')
    for x in (-.62, -.3, .02): chilli_string(P, (x, y, z - .01), R.uniform(.72, .85), R)
    zc = PZE - .2; yc = PYP - .16                       # P3: the corn hangs across the porch front
    along('Porch_Pole', (PX0 - .02, yc, zc), (PX1 + .02, yc, zc), .02, P['pole'], verts=8, group='Main', grain='x')
    for x in (PX0 + .1, PX1 - .1): along('Porch_Pole_Tie', (x, yc, zc), (x, PYP, zc + .1), .008, P['twine'], verts=5, group='Main')
    for i in range(9): corn_bunch(P, (PX0 + .06 + i * (PX1 - PX0 - .12) / 8 + R.uniform(-.015, .015), yc + R.uniform(-.015, .015), zc - .015 - R.uniform(0, .04)), R)
    zb = 2.45; yb = YB + .14                            # back: a pole on two pegs left of the bigger window (seen from behind: right)
    for x in (-1.7, -.15): cyl('Peg', (x, YB + .07, zb - .02), .018, .18, P['timber'], axis='y', verts=8, group='Wood')
    along('Back_Pole', (-1.85, yb, zb), (0., yb, zb), .02, P['pole'], verts=8, group='Main', grain='x')
    for x in (-1.6, -1.36, -1.12): chilli_string(P, (x, yb + .01, zb - .01), R.uniform(.6, .75), R)
    for i in range(6): corn_bunch(P, (-.86 + i * .14, yb + .01, zb - .015 - R.uniform(0, .04)), R)


# ------------------------------------------------------------------ east shed and firewood, props
def shed(P, R):
    y0, y1 = SHY; yc = (y0 + y1) / 2; sl = math.atan2(SHT - SHL, SHE - X1); zt = lambda x: SHT + (SHL - SHT) * (x - X1) / (SHE - X1)
    box('Shed_Floor', ((X1 + .12 + SHX + .15) / 2, yc, .025), (SHX - X1 + .03, y1 - y0, .05), P['shed_earth'], bevel=.01, seg=1, uvw=.3)
    for y in (y0 + .12, y1 - .12):
        rbox('Shed_Post_Pad', (SHX, y, .07), (.26, .26, .14), P['stone'][1], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=int(y * 10) + 500, div=.25, flat='zZ', group='Stone')
        box('Shed_Post', (SHX, y, (.14 + zt(SHX) - .2) / 2), (.12, .12, zt(SHX) - .34), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
        s = 1 if y < yc else -1
        along('Shed_Brace', (SHX, y, zt(SHX) - .65), (SHX, y + s * .42, zt(SHX) - .2), .032, P['timber'], verts=6, group='Wood', grain='z', detail=1)
        box('Shed_Tie', ((X1 + SHX) / 2, y, zt(SHX) - .24), (SHX - X1, .09, .09), P['timber'], bevel=.008, seg=1, group='Wood', grain='x')
    box('Shed_Beam', (SHX, yc, zt(SHX) - .115), (.14, y1 - y0 + .1, .14), P['timber'], bevel=.01, seg=2, group='Wood', grain='y')
    box('Shed_Ledger', (X1 + .07, yc, zt(X1) - .13), (.14, y1 - y0, .14), P['timber'], bevel=.01, seg=2, group='Wood', grain='y')
    L = (SHE - X1) / math.cos(sl); xm = (X1 + SHE) / 2
    for i in range(6): box('Shed_Rafter', (xm, y0 + .1 + (y1 - y0 - .2) * i / 5, zt(xm) - .075), (L, .075, .09), P['timber'], bevel=.008, seg=2, rot=(0, sl, 0), group='Wood', grain='x')
    box('Shed_Boards', (xm, yc, zt(xm) - .016), (L, y1 - y0 + .16, .03), P['boards'], bevel=.004, seg=1, rot=(0, sl, 0), group='Wood', grain='x')
    box('Shed_Fascia', (SHE - .02, yc, SHL - .07), (.03, y1 - y0 + .16, .12), P['timber'], bevel=.005, seg=1, group='Wood', grain='y')
    QR.mono_tiles(P, 'Shed', (SHE, yc, SHL), (math.cos(sl), 0., -math.sin(sl)), (0., 1., 0.), L - .02, y1 - y0 + .14,
                  cell=lambda kind, k, r: (2 if (r < .3 and k < 2) or r < .08 else 0 if r < .7 else 1) + (4 if kind == 'roll' else 0))
    box('Shed_Flashing', (X1 + .035, yc, SHT + .1), (.09, y1 - y0 + .1, .1), P['ridge_mortar'], bevel=.02, seg=2, grain='y')
    # the firewood rack along the gable: two sleepers, end stakes, split wood stacked with its ends to the open side
    with xf(T(X1 + .16, 1.35, 0.) @ RZ(math.pi / 2)):
        for ys in (-.1, -.38): along('Firewood_Sleeper', (-.95, ys, .11), (.95, ys, .11), .03, P['timber'], verts=8, group='Wood', grain='x')
        for x in (-.93, .93):
            for ys in (-.1, -.38): box('Rack_Stake', (x, ys, .75), (.06, .06, 1.35), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
        vw.stack('Firewood', -.88, .88, 0., 0., .145, 1.25, P['firewood'], R, R=(.07, .095), L=.48, stagger=True, cut=.015, uvw=1.2)
    cyl('Chopping_Block', (3.95, .1, .26), .2, .36, P['plank'], axis='z', verts=16, bevel=.012, grain='z', group='Wood')
    bamboo_basket(P, 'Shed_Basket_0', (3.35, .05, .08), s=1.1)
    bamboo_basket(P, 'Shed_Basket_1', (4.15, 1.9, .08), s=.85)
    with xf(T(X1 + .09, .0, 1.25) @ RZ(math.pi / 2)): bamboo_tray(P, (0., 0., 0.), R=.32, tilt=math.radians(83))


def porch(P, R):
    """P3: a small tiled porch on two posts over the window right of the steps, its top under the main eave, with a plank counter."""
    xc, w = (PX0 + PX1) / 2, PX1 - PX0; yt = YF - .03; sl = math.atan2(PZT - PZE, yt - PYE); zt = lambda y: PZE + (PZT - PZE) * (y - PYE) / (yt - PYE); L = (yt - PYE) / math.cos(sl); ym = (yt + PYE) / 2
    for x in (PX0 + .08, PX1 - .08):
        rbox('Porch_Post_Pad', (x, PYP, PL + .05), (.2, .2, .1), P['stone'][1], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=int(x * 10) + 540, div=.25, flat='zZ', group='Stone')
        box('Porch_Post', (x, PYP, (PL + .1 + zt(PYP) - .2) / 2), (.1, .1, zt(PYP) - .3 - PL), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
        s = 1 if x < xc else -1
        along('Porch_Brace', (x, PYP, zt(PYP) - .58), (x + s * .34, PYP, zt(PYP) - .2), .026, P['timber'], verts=6, group='Wood', grain='z', detail=1)
        box('Porch_Tie', (x, (YF + PYP) / 2, zt(PYP) - .23), (.075, YF - PYP, .08), P['timber'], bevel=.008, seg=1, group='Wood', grain='y')
    box('Porch_Beam', (xc, PYP, zt(PYP) - .125), (w + .06, .11, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    box('Porch_Ledger', (xc, YF - .06, zt(YF - .06) - .15), (w, .12, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    for i in range(5): box('Porch_Rafter', (PX0 + .06 + (w - .12) * i / 4, ym, zt(ym) - .07), (.06, L, .08), P['timber'], bevel=.007, seg=1, rot=(sl, 0, 0), group='Wood', grain='y')
    box('Porch_Boards', (xc, ym, zt(ym) - .016), (w + .12, L, .03), P['boards'], bevel=.004, seg=1, rot=(sl, 0, 0), group='Wood', grain='y')
    box('Porch_Fascia', (xc, PYE + .02, PZE - .06), (w + .12, .03, .11), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
    QR.mono_tiles(P, 'Porch', (xc, PYE, PZE), (0., -math.cos(sl), -math.sin(sl)), (1., 0., 0.), L - .02, w + .12,
                  cell=lambda kind, k, r: (2 if (r < .3 and k < 2) or r < .1 else 0 if r < .65 else 1) + (4 if kind == 'roll' else 0))
    box('Porch_Flashing', (xc, YF - .04, PZT + .1), (w + .1, .08, .1), P['ridge_mortar'], bevel=.02, seg=2, grain='x')
    for x in (PX0 + .22, PX1 - .22):
        for y in (YF - .22, YF - .5): box('Counter_Leg', (x, y, PL + .3), (.055, .055, .6), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
    for j in range(3): box('Counter_Plank', (xc, YF - .2 - j * .16, PL + .62 + .002 * (j % 2)), (w - .18 + .03 * (j % 2), .15, .04), P['plank'], bevel=.006, seg=1, group='Wood', grain='x')
    for i, x in enumerate((PX0 + .25, PX0 + .5)): clay_jar(P, f'Counter_Jar_{i}', (x, YF - .34, PL + .642), (.34, .27)[i], lid=False, seed=3. + i)
    bamboo_basket(P, 'Counter_Basket', (PX1 - .36, YF - .34, PL + .642), s=.8)


def lighten(P):
    """Round-overs a centimetre wide on parts the size of a coin: one segment is enough."""
    for o in S['parts']:
        if o.name.startswith(('Eave_Cap', 'Shed_Eave_Cap', 'Porch_Eave_Cap', 'Verge_Rolls', 'Ridge_Cap', 'Verge_Bed')):
            for m in list(o.modifiers):
                if m.type == 'BEVEL':
                    if 'Boss' in o.name: o.modifiers.remove(m)
                    else: m.segments = 1


def potted(P, R, name, p, s):
    x, y, z = p
    lathe(name, [(0., 0.), (.11, 0.), (.125, .02), (.165, .2), (.175, .22), (.15, .22), (.14, .17), (0., .17)], p, P['clay'], seg=18, uvw=1.)
    V, F = [], []
    for q in range(90):
        a = q * 2.39996; t = math.sqrt((q + .5) / 90); up = R.uniform(.12, .52) * (1.15 - .6 * t)
        c = Vector((x + math.cos(a) * t * .26 * s, y + math.sin(a) * t * .24 * s, z + .17 + up * s)); ln = R.uniform(.07, .12) * s
        o = (Vector((math.cos(a), math.sin(a), 0.)) * (.3 + t) + Vector((0, 0, R.uniform(.1, .7)))).normalized(); v = o.cross(Vector((0, 0, 1))).normalized() * ln * .32; b = len(V)
        V += [tuple(c), tuple(c + o * ln * .5 + v), tuple(c + o * ln), tuple(c + o * ln * .5 - v)]; F.append((b, b + 1, b + 2, b + 3))
    mesh(name + '_Leaves', V, F, P['pot_leaf'], group='Main', detail=1, grain='z', solid=.002, uvw=.4)
    for q in range(7):
        a = q * 2.4; along(name + '_Stem', (x + math.cos(a) * .03, y + math.sin(a) * .03, z + .15), (x + math.cos(a) * .16 * s, y + math.sin(a) * .16 * s, z + .17 + .36 * s), .006, P['vine_stem'], verts=4, group='Main', detail=1)


def props(P, R):
    potted(P, R, 'Pot_0', (1.48, YF - .24, PL), .9); potted(P, R, 'Pot_1', (-1.18, -.75, PL), .85)
    for i, (x, s) in enumerate(((-1.2, .62), (-.88, .5), (-.6, .66), (-.28, .46), (1.97, .55), (2.26, .66), (2.56, .46))):
        clay_jar(P, f'Terrace_Jar_{i}', (x, TER[2] + .3 + R.uniform(-.03, .03), PL), s, lid=i % 3 != 1, seed=.7 + i * .9)
    clay_jar(P, 'Yard_Jar', (W1 + .42, -2.8, 0.), .85, lid=True, seed=2.4)
    with xf(T(2.1, YB + .16, 0.) @ RZ(math.pi)):               # firewood along the back wall
        for ys in (-.08, -.32): along('Firewood_Sleeper', (-.72, ys, .031), (.72, ys, .031), .03, P['timber'], verts=8, group='Wood', grain='x')
        vw.stack('Firewood_Back', -.68, .68, 0., 0., .065, .72, P['firewood'], R, R=(.07, .095), L=.42, stagger=True, cut=.015, uvw=1.2)
    with xf(T(W0, (WF + YF) / 2, 0.) @ RZ(-math.pi / 2)): Q.climber(P, R, .68, .56, .78, WTOP_S - .1)
    for _ in range(46):
        x, y = R.choice(((R.uniform(X0, X1), YB + .3), (W0 - .28, R.uniform(WF, YB)), (R.uniform(W0, W1), WF - .28), (R.uniform(TER[0], -.1), TER[2] - .12), (R.uniform(1.7, 3.), TER[2] - .12)))
        if y > YB and 1.3 < x < 2.9: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .05, YB + .13, 0., WTOP)
    prism(W0 - .13, W1 + .13, WF - .13, YF - .05, 0., WTOP_S)
    prism(W1 + .13, TER[1], TER[2] - .03, YF - .05, 0., PL)
    for j in range(3): prism(DOOR_X - STEP_W / 2, DOOR_X + STEP_W / 2, TER[2] - .32 * (3 - j) - .03, TER[2] - .03, 0., PL * (j + 1) / 4)
    prism(W1 + .13, W1 + .54, -2.43, -1.38, 0., PL_S / 2)
    prism(-1.4, -.1, TER[2] + .1, TER[2] + .5, PL, PL + .55); prism(1.8, 2.72, TER[2] + .1, TER[2] + .5, PL, PL + .55)
    for x in (PX0 + .08, PX1 - .08): prism(x - .1, x + .1, PYP - .1, PYP + .1, PL, PZE)
    prism(PX0 + .1, PX1 - .1, YF - .58, YF - .12, PL, PL + .66)
    prism(X1 + .13, X1 + .68, .35, 2.35, 0., 1.35)
    for y in (SHY[0] + .12, SHY[1] - .12): prism(SHX - .13, SHX + .13, y - .13, y + .13, 0., SHL)
    prism(3.75, 4.15, -.1, .3, 0., .45)
    prism(1.35, 2.85, YB + .13, YB + .62, 0., .75)
    prism(W1 + .13, W1 + .75, -3.1, -2.5, 0., .7)
    return V, F


def palette():
    keep = QR.PREFIX, QR.QX_CELLS, QR.RIDGE_TILE
    QR.qx3(); P = Q.palette()                             # qx3 tiles (review 2026-12-06): per-tile shade, moss in the low places, low ridge
    # (was QR.lighter(): the QX2_RoofTiles set, kept on disk for the pushed H04 v002 and the batch's v001 exports)
    QR.PREFIX, QR.QX_CELLS, QR.RIDGE_TILE = keep
    P['ridge_mortar'] = Q.cm.stone('QX3_Ridge_Mortar', light=(.085, .074, .06), dark=(.046, .04, .033), ochre=(.08, .066, .046), moss=1.0, crack=.2, lichen=.4)   # a dark lime bed, not a pale band
    P['chili'] = [YS.chili_mat('QX_Chili_Red', (.22, .024, .011), .42, 'YP08a'), YS.chili_mat('QX_Chili_Deep', (.15, .017, .008), .42, 'YP08b'), YS.chili_mat('QX_Chili_Brown', (.19, .042, .016), .48, 'YP08c')]
    P['firewood'] = vw.firewood('QX_Firewood', bark=((.055, .042, .03), (.13, .1, .07)), split=((.17, .11, .06), (.36, .25, .145)), heart=(.24, .135, .06))
    P['pot_leaf'] = Q.cm.weed_leaf('QX_Pot_Leaf', (.05, .085, .025), (.12, .19, .05), (.2, .24, .07))
    P['shed_earth'] = Q.cm.packed_earth('QX_Yard_Earth', dark=(.075, .056, .037), light=(.17, .128, .082), rough=.92, wet_top=-1., wet_low=-2., dry_low=-.1, dry_top=0.)
    P['corn'] = __import__('ti_mats').plain('QX_Corn', (.55, .31, .04), rough=.5, noise=.35, scale=90., bump=.4)
    P['husk'] = __import__('mk_mats').bamboo('QX_Corn_Husk', green=(.36, .29, .15), straw=(.42, .34, .18))
    return P


def build(P):
    R = random.Random('H04')
    VR.configure(**SIDE); R_['side'] = dict(z=VR.CFG['roof_z'], D=SIDE['depth_front'], xe=abs(VR.CFG['x0']) + .2)
    VR.configure(**MAIN); R_['main'] = dict(z=VR.CFG['roof_z'], D=MAIN['depth_front'], xe=abs(VR.CFG['x0']) + .2)
    terrace(P, R); walls(P, R); roof_fill(P)
    def cell(kind, side, x, k, r):
        patch = math.sin(x * 1.9 + side) * math.sin(k * .8 + x * .7 + side * 2.) + .5 * math.sin(x * 4.3 + k * 1.7)
        return (2 if patch > .55 + r * .5 or (k < 2 and r < .2) else 3 if r > .88 else 1 if r < .36 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(MXC, MYC, 0.)): roof(P, 'main', cell, R)
    VR.configure(**SIDE)
    with xf(T(SX, SYC, 0.) @ RZ(math.pi / 2)): roof(P, 'side', cell, R)
    for o in S['parts']:
        m = re.fullmatch(r'Roof_Tiles_(-?1)_LOD(\d)\.\d+', o.name)
        if m: o.name = f'Roof_Tiles_Side_{m.group(1)}_LOD{m.group(2)}'
    valley(P); shed(P, R); porch(P, R); dried(P, R); props(P, R); lighten(P)
    socket('Socket_Door', (DOOR_X, YF, PL), rot=(0, 0, math.pi)); socket('Socket_Wing_Door', (W1, -1.9, PL_S), rot=(0, 0, math.pi / 2)); socket('Socket_Shed', (3.8, 1., .08))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh04')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H04 樹後 L 院（工作包 2026-12-01 B 批樣品）：10 × 7 m 地塊，一層，正面（落點圖紅邊）。正房在後、屋脊順長邊；左側廂房較矮、山牆朝前，屋頂鑽進正房簷下，屋脊插進正房前坡，交線鋪天溝瓦。'
        '正面照 P3：0.5 m 亂石台、四級登台、台邊一排陶罐；深褐木板壁、雙扇木門、三串辣椒，台右小瓦棚掛玉米、棚下木板台（P1、P3）。東端開敞小棚和柴架、背面窗旁掛玉米辣椒（工作包 N1 文字）。'
        '屋頂接合同 H08（qx_roof.py），黛黑瓦用 QX_Shared 較亮的第二套貼圖 QX2_RoofTiles。碰撞：正房、廂房、石台石階、廂房踏石、陶罐、小瓦棚柱與木板台、柴架、棚柱、砍柴墩、後牆柴堆。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H08_Lane1'].items() if k not in ('zh', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh04', method='procedural mesh construction (art/source/village-houses-b/qx_h04.py on qx_house.py, qx_roof.py, vh_roof.py); procedural shaders baked to '
                  'three atlases (Main 4096, Stone 2048, Wood 4096); roof tiles on the shared 1024 QX tile texture, lighter set QX2_RoofTiles (QX_Shared)')
    ASSETS['H04_TreeYard'] = dict(common, ver='v004', zh='青溪民居 H04 樹後 L 院', palette=palette, build=build, limit=(10., 7., 6.), box=((-5., -3.5, 0.), (5., 3.5, 6.)),
                                  ref='H04/H04-cand-2', reference='art/references/H04/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                  slot_xy=(-9.68, 19.21), rot_z_deg=21.01, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, MYC) for x in (X0 + .5, MXC, X1 - .5)]; wr = [down(SX, y) for y in (-2.6, -1.8)]
    check('main_ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.5, {'ridge_top_m': ridge})
    check('wing_ridge_lower_than_main', all(wr) and max(wr) < min(ridge) - .5, {'wing_ridge_m': wr})
    ef = hit((1.8, -12., 3.14), (0, 1, 0), 1)
    check('front_eave_overhang_about_1m', ef is not None and .9 < YF - ef < 1.12, {'front_eave_y_m': ef, 'front_wall_y_m': YF})
    t = down(DOOR_X, TER[2] + .5, 2.); check('terrace_height', t is not None and abs(t - PL) < .04, {'terrace_top_m': t})
    d = hit((DOOR_X, -12., PL + 1.2), (0, 1, 0), 1); w = hit((SX, -12., .9), (0, 1, 0), 1)
    check('front_door_and_wing_forward', d is not None and w is not None and abs(d - YF) < .2 and w < WF + .05, {'door_y_m': d, 'wing_front_y_m': w})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .2 + (X1 - X0 - .4) * i / 24 for i in range(25)] for y in [YF - .8 + (YB - YF + 1.4) * j / 16 for j in range(17)] if (down(x, y) or 0) < 2.6]
    check('no_holes_in_main_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge, 'wing_ridge_m': wr}
