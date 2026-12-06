"""H12, lane 5 (work pack 2026-12-01 B-150h, batch A). Lot 8 x 6 m at (25.16, -68.1), front -Y (south-east, to the lane), two storeys.

H3 sees it close (30 m, nothing in between on the placement plan): upstairs a wide lattice window with both leaves swung open and a pot of
flowers on the sill, a small window beside it; along the ground floor's front a tiled lean-to on bracketed beams with two lanterns under it,
a lattice window and a plank door. The pack's table says one storey; its text and H3 say two, which this follows. H2 (back corner): a
round sieve on the wall, a bamboo trellis with a flowering gourd vine. A2: two big jars at the door, herbs on the wall. Rest: H12-cand-1.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h17.py; vine and hood as qx_h02.py.
"""
import math, random
from mathutils import Vector
from ti_core import S, box, mesh, socket, xf, T, RZ, cyl, lathe
from cr_parts import rbox
import fr_parts as FP
import vl_roof as RF
import vh_roof as VR
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import qx_h04 as H4
import qx_h05 as H5
import qx_h02 as H2
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

"""H13, lane 6 (work pack 2026-12-01 B-150h, batch A). Lot 7 x 6 m at (43.98, -61.25), front -Y (to the lane), two storeys, half fallen in.

The pack: an old two-storey house, its right half's upper storey caved in at the front corner: tiles slid off, snapped rafters and the
heavy timber frame showing, the wall's broken edge ragged, fallen tiles and stones heaped at its foot. The left half's upper floor still
stands with a lattice window; downstairs is still lived in: an old plank door, a lattice window, a short tiled lean-to on braces with two
long chilli strings and a bunch of corn under it, a jar at the door; the gables show the timber frame. H2 (side), T2 (back), E3 (front)
are 35-50 m off. The pack's table says one storey; its text and H2 say two, which this follows. Rest: H13-cand-1.
Roof joinery qx_roof.py (eave with a keep for the gap); parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h12.py.
"""
import math, random
import bmesh
from mathutils import Vector, noise
from ti_core import S, box, mesh, socket, xf, T, RZ, cyl, lathe
from cr_parts import rbox, sheet
import fr_parts as FP
import vl_roof as RF
import vh_roof as VR
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import qx_h04 as H4
import qx_h05 as H5
import qx_h02 as H2
from vh_court import along, clay_jar

WT = .3
X0, X1, YF, YB = -2.6, 2.6, -1.45, 1.45          # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 5.0
FOOT = .7
FLOOR = 2.85                                       # the upper floor's beam line
ROOF = dict(z0=4.8, rise=1.5, depth_front=2.45, depth_back=2.45, xh=2.93, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = .25, .95, 2.1
UP_S, UP_H = 3.45, 4.3
HOOD_X, HOOD_W, HOOD_HEAD = -.5, 3.9, 2.2           # the short lean-to over the window and door
HEAP = (1.55, 3.05, YF - 1.05)                     # the heap of fallen tiles and stones at the front right corner: x from, x to, y out to


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


def gone(side, x, t, m=0.):
    """The caved-in stretch of the front slope (VH frame, t 0 at the ridge, 1 at the eave): wider at the eave, ragged; m shrinks it."""
    if side > 0 or t < .08 + m: return False
    j = .16 * noise.noise(Vector((x * 2.3, t * 3.1, 1.7))); j2 = .12 * noise.noise(Vector((x * 1.9, t * 2.7, 5.3)))
    return .5 + .75 * (1 - t) + j + m < x < 2.5 - .25 * (1 - t) + j2 - m


def front_keep(x, z):
    """Front wall: whole left of x 0.55; right of it the upper storey broke away down to a ragged line, a stone pier left at the corner."""
    if x < .55: return True
    n = .3 * noise.noise(Vector((x * 3.3, z * 2.5, 3.1))) + .12 * noise.noise(Vector((x * 9.3, z * 4.1, 4.4)))
    h = FLOOR + .45 + n
    h = max(h, WTOP - (x - .55) / .55 * (WTOP - FLOOR - .45))       # the break's left edge steps down
    if x > 2.1: h = max(h, FLOOR + .45 + (x - 2.1) / .5 * 1.05 + n)   # the corner pier
    return z < h


def east_keep(x, z):
    """East gable (local x = global y): its front part broke down from the corner."""
    if x > -.45: return True
    n = .18 * noise.noise(Vector((x * 2.9, z * 2.1, 7.7)))
    return z < FLOOR + .45 + (x + 1.45) / 1.0 * (WTOP - FLOOR - .45) + n


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door'), (-1.75, 1.0, 1.0, 1.95, 'window'),
                                       (-1.55, .8, UP_S, UP_H, 'window'), (.1, .62, UP_S + .05, UP_H - .1, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(1.4, .75, UP_S + .05, UP_H - .1, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
}
KEEP = {'Front': front_keep, 'East': east_keep}


def slab(name, L, ops, z0, z1, y0, y1, mat_out, mat_in, keep=None, step=.06, uv_in=.12):
    """vh_court.slab with a keep(x, z) cut on a finer grid (the broken edge is ragged), as vl_house.wall_slab."""
    xs = {-L / 2, L / 2}; zs = {z0, z1}
    for cx, w, sill, head, kind in ops:
        xs |= {cx - w / 2, cx + w / 2}; zs |= {max(z0, sill), min(z1, head)}
    xs, zs = sorted(xs), sorted(zs)
    if keep:
        fx, fz = [], []
        for a, b in zip(xs, xs[1:]):
            n = max(1, round((b - a) / step)); fx += [a + (b - a) * q / n for q in range(n)]
        for a, b in zip(zs, zs[1:]):
            n = max(1, round((b - a) / step)); fz += [a + (b - a) * q / n for q in range(n)]
        xs, zs = fx + [xs[-1]], fz + [zs[-1]]
    opening = lambda x, z: any(cx - w / 2 < x < cx + w / 2 and sill < z < head for cx, w, sill, head, kind in ops)
    kept = {(i, j) for i in range(len(xs) - 1) for j in range(len(zs) - 1)
            if not opening((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2) and (keep is None or keep((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2))}
    idx = {}; V = []
    def vid(s, i, j):
        if (s, i, j) not in idx: idx[(s, i, j)] = len(V); V.append((xs[i], y0 if s == 0 else y1, zs[j]))
        return idx[(s, i, j)]
    F, W, MI = [], [], []
    for i, j in kept:
        F.append((vid(0, i, j), vid(0, i + 1, j), vid(0, i + 1, j + 1), vid(0, i, j + 1))); W.append(1.); MI.append(0)
        F.append((vid(1, i, j), vid(1, i, j + 1), vid(1, i + 1, j + 1), vid(1, i + 1, j))); W.append(uv_in); MI.append(1)
        for (di, dj), (a, b) in (((0, -1), ((i, j), (i + 1, j))), ((1, 0), ((i + 1, j), (i + 1, j + 1))), ((0, 1), ((i + 1, j + 1), (i, j + 1))), ((-1, 0), ((i, j + 1), (i, j)))):
            if (i + di, j + dj) in kept: continue
            F.append((vid(0, *b), vid(0, *a), vid(1, *a), vid(1, *b))); W.append(.5); MI.append(0)
    o = mesh(name, V, F, mat_out, grain='x')
    o.data.materials.append(mat_in)
    o.data.polygons.foreach_set('material_index', MI)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    at = o.data.attributes.new('uvw', 'FLOAT', 'FACE'); at.data.foreach_set('value', W)
    return o


def walls(P, R):
    box('House_Core', (CX, CY, PL / 2 - .02), (X1 - X0 - .06, YB - YF - .06, PL - .04), P['mortar'], bevel=0., uvw=.12)
    for name, (c, ang, L, ops, lng) in SPEC.items():
        full = YB - YF if not lng else L
        kp = KEEP.get(name)
        with xf(T(c[0], c[1], 0.) @ RZ(ang)):
            slab(f'Wall_{name}', full - .004 if not lng else L - .02, ops, PL - .02, WTOP - (.14 if lng else 0.), 0., WT, P['plaster'], P['plaster_in'], keep=kp)
            if name == 'Front':      # the top plate only over the standing part
                box('Wall_Plate_Front', ((X0 - .07 + .5) / 2, .1, WTOP - .07), (.5 - X0 + .07, .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            elif name == 'East':
                box('Wall_Plate_East', ((-.4 + L / 2 - .1) / 2, .17, WTOP - .07), (L / 2 - .1 + .4, .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            else:
                box(f'Wall_Plate_{name}', (0., .1 if lng else .17, WTOP - .07), (L + (.14 if lng else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            box(f'Floor_Band_{name}', (0., -.035, FLOOR), (full - .12, .1, .17), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            for x in (-full / 2 + .5, 0., full / 2 - .5) if lng else (0.,):
                if not any(abs(x - o[0]) < o[1] / 2 + .15 and o[2] < FLOOR < o[3] for o in ops):
                    box('Joist_End', (x, -.07, FLOOR + .02), (.13, .12, .13), P['timber'], bevel=.012, seg=2, group='Wood', grain='y')
            if not lng:              # the gables: the heavy timber frame shows on the face (cand-1): corner and middle posts, a rail, a king post
                zt = WTOP - .1
                for x in (-full / 2 + .14, 0., full / 2 - .14):
                    box('Gable_Frame_Post', (x, -.05, (FOOT + zt) / 2), (.2, .12, zt - FOOT), P['timber'], bevel=.014, seg=2, group='Wood', grain='z')
                    cyl('Post_Base_Stone', (x, -.06, FOOT - .1), .17, .2, P['stone'][0], verts=8, bevel=.012, group='Stone')
                for z in (1.55, 4.1):
                    for xa, xb in ((-full / 2 + .24, -.1), (.1, full / 2 - .24)):
                        if name == 'East' and xa < 0 and z > FLOOR: continue           # the rail went with the broken front part
                        box('Gable_Frame_Rail', ((xa + xb) / 2, -.04, z), (xb - xa, .1, .15), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
                box('Gable_Frame_Head', (0., -.05, zt + .02), (full + .1, .13, .16), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
                box('Gable_King_Post', (0., -.07, (zt + VR.z(0., 0.) + RF.UNDER_TOP - RF.UNDER_T - .25) / 2 + .05), (.16, .1, VR.z(0., 0.) - zt - .2), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
                for e in (-1, 1):
                    along('Gable_Strut', (e * .1, -.07, zt + .15), (e * .75, -.07, zt + .15 + .75 * ROOF['rise'] / ROOF['depth_front'] * 1.9), .05, P['timber'], verts=6, group='Wood', grain='z')
            xa, xb = -full / 2 + .1, full / 2 - .1; spans = [(xa, xb, FOOT + .18)]
            for cx, w, sill, hd, kind in ops:
                if kind == 'door': spans = [(xa, cx - w / 2 - .12, FOOT + .18), (cx - w / 2 - .12, cx + w / 2 + .12, PL), (cx + w / 2 + .12, xb, FOOT + .18)]
            ph = R.uniform(0, 6.28)
            for i, (a, b, t) in enumerate(spans):
                low = t <= PL
                keep = (lambda x, z: True) if low else (lambda x, z: z < FOOT - .12 or z < FOOT + .05 * math.sin(x * 2.3 + ph))
                QB.bed(f'Foot_Bed_{name}_{i}', a, b, 0., PL - .015 if low else FOOT - .1, P['mortar'], Q.foot_proud)
                QB.panel(f'Foot_Stone_{name}_{i}', R, a, b, 0., t, P['wall_stone'], Q.foot_proud, size=(.44, .26), keep=keep)
            if name == 'Front':      # the broken edge of the upper wall: the rubble core shows as loose stones along the break
                for k in range(70):
                    x = R.uniform(.5, 2.55); zc = next((z for z in [FLOOR + .3 + q * .04 for q in range(60)] if not front_keep(x, z)), None)
                    if zc is None or zc > WTOP - .2: continue
                    sz = (R.uniform(.16, .32), R.uniform(.2, .3), R.uniform(.1, .17))
                    rbox('Break_Stone', (x, WT * R.uniform(.35, .65), zc - sz[2] * R.uniform(.15, .45)), sz, R.choice(P['wall_stone']), r=.02, amp=.012, freq=4., chips=2, seed=1300 + k, div=.08,
                         rot=(R.uniform(-.2, .2), R.uniform(-.25, .25), R.uniform(-.3, .3)), group='Stone')
            if name == 'East':
                for k in range(36):
                    x = R.uniform(-1.45, -.4); zc = next((z for z in [FLOOR + .3 + q * .04 for q in range(60)] if not east_keep(x, z)), None)
                    if zc is None or zc > WTOP - .2: continue
                    sz = (R.uniform(.16, .3), R.uniform(.2, .3), R.uniform(.1, .16))
                    rbox('Break_Stone', (x, WT * R.uniform(.35, .65), zc - sz[2] * R.uniform(.15, .45)), sz, R.choice(P['wall_stone']), r=.02, amp=.012, freq=4., chips=2, seed=1340 + k, div=.08,
                         rot=(R.uniform(-.2, .2), R.uniform(-.25, .25), R.uniform(-.3, .3)), group='Stone')
            for cx, w, sill, hd, kind in ops:
                if kind == 'window': Q.lattice_window(P, R, f'Window_{name}_{cx:+.1f}_{sill:.0f}', cx, sill, w, hd - sill)
                else:
                    box(f'Lintel_{name}', (cx, -.03, hd + .06), (w + .34, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                    Q.door1(P, R, cx, w, hd)
            if name == 'Front':      # the short lean-to over the window and door on braced beams, a third beam in the middle
                H2.hood(P, R, 'Front', HOOD_X, HOOD_HEAD, W=HOOD_W, dep=.9)
                z_wall, z_out = HOOD_HEAD + .55, HOOD_HEAD + .3; dep = .9; slope = math.atan2(z_wall - z_out, dep)
                x = HOOD_X + .1
                box('Hood_Beam', (x, -dep / 2 - .02, (z_wall + z_out) / 2 - .1), (.09, dep + .12, .11), P['timber'], bevel=.008, seg=2, rot=(slope, 0, 0), group='Wood', grain='y')
                along('Hood_Brace', (x, -.02, z_out - .69), (x, -dep + .15, z_out - .14), .042, P['timber'], verts=6, group='Wood', grain='z')
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.8, 1.2); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(1350 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (.5, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, -.45), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .85, CY + .85):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')
    # the upper floor shows through the gap: plank deck on joists, a little debris on it
    box('Upper_Floor', (CX, CY, FLOOR + .12), (X1 - X0 - 2 * WT - .02, YB - YF - 2 * WT - .02, .08), P['plank'], bevel=.006, seg=1, group='Wood', grain='x')
    for k in range(9):
        x, y = R.uniform(.7, 2.1), R.uniform(YF + WT + .05, YF + WT + 1.)
        rbox('Floor_Debris', (x, y, FLOOR + .2), (R.uniform(.12, .26), R.uniform(.1, .2), R.uniform(.07, .12)), R.choice(P['wall_stone']), r=.02, amp=.01, freq=4., chips=2, seed=1380 + k, div=.08,
             rot=(R.uniform(-.2, .2), R.uniform(-.2, .2), R.uniform(0, 3.)), group='Stone', detail=1)


def roof(P, R, cell):
    """QR.build with the gap in the front slope: tiles and boards gone over it, the eave stopped either side, snapped rafters in it."""
    hole = lambda side, x, k: gone(side, x, 1 - (k + .5) / RF.N_COURSE)
    cut = lambda side, x, t: gone(side, x, t, m=.1)
    for side in (-1, 1):
        RF.tiles(P, side, hole=hole, cell=cell)
        VR.underlay(P, side, cut=cut)
        QR.eave(P, side, keep=(lambda x: not gone(-1, x, .97, m=-.05)) if side < 0 else (lambda x: True))
    VR.barge_boards(P); QR.verge(P)
    for sx in (-1, 1):
        x = sx * (abs(VR.CFG['x0']) + .182); zt = VR.z(x, 0.) - .02
        QR.extrude_profile('Gable_Pendant', [(-.14, 0.), (-.15, -.16), (-.08, -.2), (-.1, -.3), (0., -.42), (.1, -.3), (.08, -.2), (.15, -.16), (.14, 0.)], .035, P['timber'], plane='yz', p=(x, 0., zt), bevel=.004, group='Wood', grain='z')
    QR.ridge(P, R)
    D = VR.CFG['depth'][-1]; zr = lambda x, t: VR.z(x, t) + RF.UNDER_TOP - RF.UNDER_T - .002
    for i, x in enumerate((.85, 1.25, 1.65, 2.05)):             # rafters from the ridge, snapped part way down; two sag into the room
        t_brk = R.uniform(.45, .8)
        pts = [(x, -t * D, zr(x, t)) for t in (.02, t_brk / 2, t_brk)]
        if i % 2:
            a = Vector(pts[0]); b = Vector(pts[-1]); drop = Vector((0., -.15, -1.1))
            pts = [tuple(a), tuple(a + (b - a) * .55 + drop * .3), tuple(a + (b - a) * .85 + drop)]
        RF.sweep_box('Broken_Rafter', pts, .09, .11, P['timber'], group='Wood', grain='y')
        tip = Vector(pts[-1]); d = (tip - Vector(pts[-2])).normalized()
        for k in range(3):
            b0 = tip + Vector((R.uniform(-.025, .025), R.uniform(-.025, .025), R.uniform(-.035, -.005))) - d * .02
            mesh('Splinter', [tuple(b0), tuple(b0 + Vector((.015, 0, 0))), tuple(b0 + d * R.uniform(.1, .18) + Vector((.007, 0, .02)))], [(0, 1, 2)], P['timber'], grain='y', solid=.01, detail=1, group='Wood')
    t = .5; pts = [(x, -t * D, zr(x, t) - .13) for x in (.2, .95, 1.55)]
    pts[-1] = (pts[-1][0], pts[-1][1] - .1, pts[-1][2] - .45)              # the purlin broke and its end dropped
    RF.sweep_box('Broken_Purlin', pts, .13, .15, P['timber'], group='Wood', grain='x')
    for k in range(5):                                                   # battens left hanging at the gap's edges
        t = R.uniform(.35, .9); x0 = .5 + .75 * (1 - t) - .15; L = R.uniform(.35, .7)
        pts = [(x0, -t * D, zr(x0, t) + .07), (x0 + L, -t * D - .05, zr(x0, t) + .07 - L * R.uniform(.2, .6))]
        RF.sweep_box('Hanging_Batten', pts, .045, .03, P['timber'], group='Wood', grain='x', detail=1)


def heap(P, R):
    """The heap at the front right corner: earth and lime, stones, broken and whole tiles, a beam end, weeds."""
    xa, xb, y0 = HEAP
    def h(a, b):
        u = min(1., (a - xa) / .5, (xb - a) / .35); v = (YF - b) / (YF - y0)
        if u <= 0 or v >= 1: return 0.
        base = .95 * (1 - v) ** 1.4 * (u * u * (3 - 2 * u)) * (1. - .25 * max(0., (a - 2.4) / .6))
        lump = .07 * noise.noise(Vector((a * 3.1, b * 3.1, 2.2))) + .03 * noise.noise(Vector((a * 8.3, b * 8.3, 5.)))
        return max(0., base + lump * min(1., base * 4))
    o = FP.mound('Rubble_Heap', h, xa, xb, y0, YF + .02, P['shed_earth'], nx=26, ny=18, group='Main', uvw=.8)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < .012 for v in f.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    for i in range(60):
        a, b = R.uniform(xa + .1, xb - .1), R.uniform(y0 + .1, YF - .05); z = h(a, b)
        if z < .04 and R.random() < .6: continue
        sz = (R.uniform(.18, .42), R.uniform(.14, .3), R.uniform(.1, .2))
        lo = z < .12                                                         # on bare ground: sit the stone on z = 0, barely tilted, so no corner digs in
        tl = .12 if lo else .5
        rbox('Fallen_Stone', (a, b, max(z + sz[2] * .2, sz[2] * .5 + .01) if lo else z + sz[2] * .2), sz, R.choice(P['wall_stone']), r=.02, amp=.012, freq=4., chips=2, seed=1400 + i, div=.08,
             rot=(R.uniform(-tl, tl), R.uniform(-tl, tl), R.uniform(0, 3.)), group='Stone', detail=1 if i % 3 else 0)
    for i in range(30):
        a, b = R.uniform(xa, xb - .1), R.uniform(y0 + .05, YF - .05); z = h(a, b)
        c = Vector((a, b, z + .05)); yaw = R.uniform(0, math.pi); L = R.uniform(.14, .26); tilt = R.uniform(-.35, .35)
        def fn(u, v, c=c, yaw=yaw, L=L, tilt=tilt):
            x = (u - .5) * .2; zz = .028 * (1 - (2 * u - 1) ** 2); y = (v - .5) * L
            return (c.x + x * math.cos(yaw) - y * math.sin(yaw), c.y + x * math.sin(yaw) + y * math.cos(yaw), max(.012, c.z + zz + tilt * y))
        sheet('Tile_Shard', 3, 2, fn, P['tile'], solid=.012, detail=1, grain='y')
    pts = [(1.85, YF - .1, 1.0), (2.4, YF - .55, .62), (2.95, YF - .95, .14)]        # a joist that came down with the floor's edge
    RF.sweep_box('Fallen_Joist', pts, .12, .14, P['timber'], group='Wood', grain='x')
    for i in range(14):
        a, b = R.uniform(xa, xb), R.uniform(y0, YF - .05)
        FP.grass_tuft('Heap_Weed', (a, b, h(a, b)), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.35, detail=2, spread=.05)


def props(P, R):
    rbox('Door_Step', (DOOR_X, YF - .33, PL / 4), (1.2, .46, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=1330, div=.25, flat='zZ', group='Stone')
    yp = YF - .12
    for x in (-.95, -.6):
        along('Chili_Hook', (x, YF - .02, HOOD_HEAD + .1), (x, yp - .1, HOOD_HEAD + .08), .008, P['timber'], verts=5, group='Wood', grain='y', detail=1)
        H4.chilli_string(P, (x, yp - .1, HOOD_HEAD + .08), 1.2, R)
    cyl('Peg', (.98, YF - .07, HOOD_HEAD + .2), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    for dx, dz in ((-.05, .1), (.05, .1), (0., -.16), (-.03, -.42)): H4.corn_bunch(P, (.98 + dx, yp - .01, HOOD_HEAD + dz), R, n=4)
    clay_jar(P, 'Door_Jar', (1.22, YF - .4, 0.), .82, lid=False, seed=3.7)
    heap(P, R)
    for _ in range(60):
        x, y = R.choice(((X1 + .24, R.uniform(YF + .1, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YF - .2), (R.uniform(X0, X1), YB + .2)))
        if abs(x - DOOR_X) < .75 and y < YF: continue
        if x > HEAP[0] - .1 and y < YF: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.14, .38), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .62, DOOR_X + .62, YF - .58, YF - .13, 0., PL / 2)
    prism(.9, 1.55, YF - .75, YF - .13, 0., .75)                       # the jar
    prism(HEAP[0] + .1, HEAP[1], HEAP[2] + .15, YF - .13, 0., .6)      # the heap (closed: a walker does not climb it)
    return V, F


def palette():
    return H5.palette()


def build(P):
    R = random.Random('H13'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # very old: dark tiles, thick moss and lichen
        patch = math.sin(x * 1.5 + side * .9) * math.sin(k * .7 + x * .5 + side) + .5 * math.sin(x * 3.3 + k * 1.1)
        return (2 if patch > .35 + r * .4 or (k < 3 and r < .45) or r < .2 else 1 if r < .5 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): roof(P, R, cell)
    props(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh13')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H13 巷6（工作包 2026-12-01 A 批）：7 × 6 m 地塊，兩層半塌老屋（工作包文字與 H2 畫面都是兩層；落點表寫 1 層，照文字與設計圖），屋脊順長邊，正面朝巷。'
        '右半二樓前角塌了：前坡瓦滑落、露出斷椽與斷檁、二樓前牆斷到參差的石塊邊、東山牆前段跟著塌，塌下的土、石塊、碎瓦和一根擱柵堆在牆腳；'
        '左半二樓完好有木格窗；一樓還住人：單扇舊木門、格窗、短瓦披簷（木斜撐）、簷下兩長串紅辣椒和一束玉米、門口陶甕。山牆外露厚木構架。'
        '其餘照三視圖 cand-1。屋頂接合同 H08（qx_roof.py，前簷在塌口處斷開），瓦用 QX2_RoofTiles。碰撞：屋體（塌口也封住）、門階、陶甕、牆腳瓦石堆。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh13', method=common['method'].replace('qx_h04.py on', 'qx_h13.py on qx_h12.py, qx_h02.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H13_Lane6'] = dict(common, ver='v001', zh='青溪民居 H13 巷6 半塌', palette=palette, build=build, limit=(7., 6., 8.), box=((-3.5, -3., 0.), (3.5, 3., 8.)),
                               ref='H13/H13-cand-1', reference='art/references/H13/ (AI three-view, Codex image_gen; proportions from the work pack)',
                               slot_xy=(43.98, -61.25), rot_z_deg=-75.93, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 6.0, {'ridge_top_m': ridge})
    ee = hit((-1.5, 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .2, -12., PL + .7), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    hz = down(-1.0, YF - .5, 4.); check('lean_to_over_ground_floor', hz is not None and HOOD_HEAD + .25 < hz < HOOD_HEAD + .8, {'lean_to_top_m': hz})
    u = hit((-1.55, -12., (UP_S + UP_H) / 2), (0, 1, 0), 1); check('upper_window_left_half', u is not None and abs(u - YF) < .25, {'upper_window_y_m': u})
    gap = [down(x, YF - .2) for x in (1.2, 1.6, 2.0)]
    check('front_corner_caved_in', sum(1 for z in gap if z is not None and z < WTOP - .4) >= 2, {'top_at_front_gap_m': gap})
    D = ROOF['depth_front']
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)]
             if not (y < 0 and gone(-1, x, abs(y) / D, m=-.35)) and (down(x, y) or 0) < 5.]
    check('no_holes_in_rest_of_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
