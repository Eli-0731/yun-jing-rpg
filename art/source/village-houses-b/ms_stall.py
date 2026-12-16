"""MS01 cloth-awning market stall (work pack 2026-11-28 B-150h, batch B; two sizes, 8 in all; this file: the sample, 3 x 2 m, sand-yellow).

Concept: docs/execution/2026-11-28/images/A1_concept_3_landmark.png (left and right foreground stalls) and A1_concept_1_overview: four
thick, weathered bamboo poles stand straight in the ground and carry a bamboo frame lashed with hemp at every joint, the pole tops standing
proud of it; a sun-faded khaki canvas lies loose over the frame, sagging deep between the bars and drooping over the edges, its front edge
hanging down ragged and torn, patched where it wore through; under it a table with a bamboo frame, a plank top and a plank shelf below.
The goods on the table are other pieces (ST01, BK01, YP08, MK01): here only sockets mark where they go.
Origin: centre of the footprint at ground level, front (the customers' side) -Y. Footprint (the canvas) 3 x 2 m.
One 2048 atlas, one material (mobile: few objects, few materials).
"""
import math, random
from mathutils import Vector
import cr_mats as cm
import mk_mats as mm
import fr_parts as FP
import vl_mats
import vh_wood as vw
from cr_parts import sheet, rope
from ti_core import S, box, torus, socket, xf, T, RZ
from vh_court import along

# ------------------------------------------------------------------ the stalls (work pack: 3 x 2 m and 2 x 1.5 m; sand-yellow, pale red, grey-blue)
VARIANTS = {
    'A': dict(w=3.0, d=2.0, cloth='sand', patches=((.22, .5, .13, .17), (.64, .26, .09, .12)), tatter=1., seed='MS01A'),
    'B': dict(w=3.0, d=2.0, cloth='red', patches=((.7, .56, .12, .15), (.31, .3, .08, .1)), tatter=.8, seed='MS01B'),
    'C': dict(w=3.0, d=2.0, cloth='blue', patches=((.42, .62, .14, .13), (.8, .3, .07, .09)), tatter=1.2, seed='MS01C'),
    'D': dict(w=3.0, d=2.0, cloth='sand', worn=True, tatter=1.7, seed='MS01D',
              patches=((.16, .58, .14, .19), (.52, .3, .11, .13), (.74, .62, .1, .16), (.36, .74, .07, .08))),
    'E': dict(w=2.0, d=1.5, cloth='sand', patches=((.6, .45, .14, .17),), tatter=.9, seed='MS01E'),
    'F': dict(w=2.0, d=1.5, cloth='red', patches=((.25, .55, .13, .15), (.68, .3, .09, .11)), tatter=1., seed='MS01F'),
    'G': dict(w=2.0, d=1.5, cloth='blue', patches=((.62, .6, .15, .16), (.26, .28, .09, .1)), tatter=1.1, seed='MS01G'),
    'H': dict(w=2.0, d=1.5, cloth='red', worn=True, tatter=1.6, seed='MS01H',
              patches=((.2, .52, .15, .2), (.62, .64, .12, .14), (.7, .26, .1, .12))),
}
CLOTH_ZH = dict(sand='米黃', red='淺紅', blue='灰藍')
VAR = VARIANTS['A']
POLE_R = .05          # concept 3: thick old culms, about 8-9 cm
BAR_R = .034
ZF, ZB = 2.15, 2.42    # front and back bar heights (the canvas sheds rain to the front)


def dims():
    w, d = VAR['w'], VAR['d']
    return w / 2 - .3, d / 2 - .2          # pole centres (x, y)


def palette(v='A'):
    P = vl_mats.palette('diligent')
    vw.apply(P, 'diligent')
    V = VARIANTS[v]; c = V['cloth']
    fd, dt, sp = (.6, 1.05, .3) if V.get('worn') else (.45, .85, .18)    # the worn ones: more sun-bleached, dirtier, more spotted
    if c == 'sand':      # undyed canvas faded to khaki sand (concept 3)
        P['canvas'] = cm.canvas('Stall_Canvas', base=(.4, .29, .15), stain=(.19, .12, .055), faded=fd, dirt=dt, seams=(.34, .67), spots=sp)
        P['patch'] = cm.canvas('Stall_Patch', base=(.27, .19, .105), stain=(.13, .08, .04), faded=.3, dirt=.8, spots=.2)
        P['patch2'] = cm.canvas('Stall_Patch_Blue', base=(.13, .135, .14), stain=(.075, .065, .05), faded=.4, dirt=.85, spots=.2)
    elif c == 'red':     # madder-dyed cloth faded to a dusty pale red (work pack: 淺紅), patched with undyed and brown scraps
        P['canvas'] = cm.canvas('Stall_Canvas', base=(.3, .13, .09), stain=(.14, .06, .04), faded=fd, dirt=dt, seams=(.34, .67), spots=sp)
        P['patch'] = cm.canvas('Stall_Patch', base=(.34, .26, .15), stain=(.16, .11, .06), faded=.35, dirt=.85, spots=.2)
        P['patch2'] = cm.canvas('Stall_Patch_Brown', base=(.2, .135, .085), stain=(.1, .065, .04), faded=.3, dirt=.8, spots=.2)
    else:                # indigo cloth faded to grey-blue (work pack: 灰藍), patched with undyed and deep indigo scraps
        P['canvas'] = cm.canvas('Stall_Canvas', base=(.12, .15, .185), stain=(.065, .07, .07), faded=fd, dirt=dt, seams=(.34, .67), spots=sp)
        P['patch'] = cm.canvas('Stall_Patch', base=(.33, .25, .14), stain=(.15, .1, .055), faded=.35, dirt=.85, spots=.2)
        P['patch2'] = cm.canvas('Stall_Patch_Indigo', base=(.075, .09, .12), stain=(.05, .05, .055), faded=.35, dirt=.85, spots=.2)
    P['pole'] = mm.bamboo('Stall_Bamboo', green=(.085, .072, .045), straw=(.21, .158, .1), ground_h=.15)
    P['twine'] = mm.hemp('Stall_Hemp', (.2, .15, .08), twist=200.0)
    P['table'] = vw.old_wood('Stall_Table_Board', (.06, .042, .028), (.2, .145, .095), weather=(.19, .175, .15), grey=.4, ground_h=.1, period=.045, checks=1.2)
    return P


# ------------------------------------------------------------------ bamboo pieces
def culm(name, p0, p1, r, P, R, node_step=.36, grain='z', node_name=None, **kw):
    """A bamboo culm from p0 to p1 with raised nodes."""
    along(name, p0, p1, r, P['pole'], verts=12, grain=grain, **kw)
    a, b = Vector(p0), Vector(p1); L = (b - a).length; d = (b - a).normalized()
    rot = tuple(Vector((0, 0, 1)).rotation_difference(d).to_euler())
    t = node_step * (.35 + .4 * R.random())
    while t < L - .06:
        torus(node_name or f'{name}_Node', tuple(a + d * t), r + .0012, .0042 if r > .035 else .0034, P['pole'], rot=rot, major=12, minor=3,
              detail=1, grain=grain, uvw=.5)
        t += node_step * (.85 + .3 * R.random())


def wraps(P, c, d, r, n=5, name='Frame_Lash', w=.006):
    """n turns of hemp round a culm of radius r at c, axis d."""
    c, d = Vector(c), Vector(d).normalized(); rot = tuple(Vector((0, 0, 1)).rotation_difference(d).to_euler())
    for i in range(n):
        torus(name, tuple(c + d * ((i - (n - 1) / 2) * (2 * w + .0008))), r + w * .8, w, P['twine'], rot=rot, major=12, minor=4, detail=1, grain='z', uvw=.5)


# ------------------------------------------------------------------ the frame
def frame(P, R):
    px, py = dims()
    off = POLE_R + BAR_R - .004                      # a bar lashed against a pole's face (pressed in a little by the binding)
    S['poles'] = []
    for i, (x, y) in enumerate(((-px, -py), (px, -py), (-px, py), (px, py))):
        zt = (ZF if y < 0 else ZB) + 2 * BAR_R + .14 + .04 * R.random()   # the pole top stands proud of the frame (concept 3)
        lean = (R.uniform(-.015, .015), R.uniform(-.012, .012))
        culm('Stall_Pole', (x, y, 0.), (x + lean[0], y + lean[1], zt), POLE_R, P, R, node_step=.38)
        S['poles'].append((x, y, zt, lean))
    lx = lambda x, y, z: x + S['poles'][(0 if x < 0 else 1) + (0 if y < 0 else 2)][3][0] * z / 2.6
    ly = lambda x, y, z: y + S['poles'][(0 if x < 0 else 1) + (0 if y < 0 else 2)][3][1] * z / 2.6
    # front and back bars along x, on the outer faces of the poles, running a little past them
    xe = px + .22
    for y, z, nm in ((-py, ZF, 'Front'), (py, ZB, 'Back')):
        yb = y - off if y < 0 else y + off
        y0b = ly(-px, y, z) + (yb - y); y1b = ly(px, y, z) + (yb - y)
        culm(f'Bar_{nm}', (-xe, y0b - .004, z), (xe, y1b + .004, z), BAR_R, P, R, node_step=.42, grain='x', node_name='Bar_Node')
        for x in (-px, px):
            wraps(P, (lx(x, y, z), ly(x, y, z), z + BAR_R + .032), (0, 0, 1), POLE_R + .002, n=5)       # round the pole above the bar
            wraps(P, (lx(x, y, z) + (.08 if x < 0 else -.08), yb, z), (1, 0, 0), BAR_R + .002, n=4)    # round the bar beside the pole
    S['bar_y'] = (-py - off, py + off)
    # side bars and a middle rafter along y, riding on the front and back bars just inside the poles
    xs = px - POLE_R - BAR_R - .006
    zs = lambda y: ZF + (ZB - ZF) * (y - S['bar_y'][0]) / (S['bar_y'][1] - S['bar_y'][0]) + 2 * BAR_R - .004
    ye0, ye1 = S['bar_y'][0] - .1, S['bar_y'][1] + .08
    for x, nm in ((-xs, 'West'), (0., 'Rafter'), (xs, 'East')):
        culm(f'Bar_{nm}', (x, ye0, zs(ye0)), (x, ye1, zs(ye1)), BAR_R * (.85 if x == 0 else 1.), P, R, node_step=.42, grain='y', node_name='Bar_Node')
        for y in S['bar_y']:
            wraps(P, (x + .05, y, zs(y) - 2 * BAR_R + .004), (1, 0, 0), BAR_R + .002, n=3)    # round the front/back bar either side of the crossing
            wraps(P, (x - .05, y, zs(y) - 2 * BAR_R + .004), (1, 0, 0), BAR_R + .002, n=3)
    S['xs'] = xs
    S['canvas_rest'] = lambda y: zs(y) + BAR_R
    # a side rail at hip height each side, lashed to the outside of the front and back poles (concept 3: the frame is braced low as well)
    zr = 1.12; rr = .026; o2 = POLE_R + rr - .004
    for x in (-px, px):
        sg = 1 if x > 0 else -1
        a = (lx(x, -py, zr) + sg * o2, -py - .12, zr); b = (lx(x, py, zr) + sg * o2, py + .12, zr)
        culm('Side_Rail', a, b, rr, P, R, node_step=.4, grain='y', node_name='Rail_Node')
        for y in (-py, py):
            wraps(P, (lx(x, y, zr), ly(x, y, zr), zr + rr + .03), (0, 0, 1), POLE_R + .002, n=5)
            wraps(P, (a[0] + (b[0] - a[0]) * ((y + py + .12) / (2 * py + .24)), y + (-.08 if y < 0 else .08), zr), (0, 1, 0), rr + .002, n=4)


# ------------------------------------------------------------------ the canvas
def canvas(P, R):
    px, py = dims()
    rest, xs = S['canvas_rest'], S['xs']
    w, d = VAR['w'], VAR['d']
    X0, X1 = -w / 2, w / 2
    Y0, Y1 = S['bar_y'][0] - .1, d / 2 - .02
    yb0, yb1 = S['bar_y']
    ph = [R.uniform(0, math.tau) for _ in range(8)]
    def surf(u, v):
        x = X0 + (X1 - X0) * u
        y = Y0 + (Y1 - Y0) * v
        z = rest(max(yb0, min(yb1, y))) + .005
        fy = max(0., min(1., (y - yb0) / (yb1 - yb0)))
        if abs(x) <= xs:                             # sags between the side bars and the rafter; a little less at the front and back bars
            a, b = (-xs, 0.) if x < 0 else (0., xs)
            fx = (x - a) / (b - a)
            z -= math.sin(math.pi * fx) * (.04 + .1 * math.sin(math.pi * fy) ** .6)
        else:                                        # past the side bars it falls away
            o = abs(x) - xs
            z -= 1.4 * o * o + .25 * o
        if y < yb0:                                  # past the front bar: rolls over it
            o = yb0 - y; z -= 2.2 * o * o + .15 * o
        elif y > yb1:
            o = y - yb1; z -= 2.6 * o * o + .25 * o
        # loose folds running down from the tie points, and a slack wave
        z += .012 * math.sin(u * 9.4 + ph[0]) * math.sin(v * 5. + ph[1]) + .006 * math.sin(u * 23. + v * 4. + ph[2])
        return (x + .008 * math.sin(v * 6. + ph[3]), y, z)
    sheet('Stall_Canvas', int(20 * w), int(18 * d), surf, P['canvas'], solid=.004, grain='x')
    S['canvas_surf'] = surf
    # the front edge hangs down, worn ragged: an irregular hem with torn notches and a few loose strips
    t = VAR['tatter']
    hem = lambda u: (.2 + .035 * math.sin(u * 5.3 + ph[4]) + t * (.025 * math.sin(u * 12.7 + ph[5]) + .012 * math.sin(u * 29. + ph[6]))
                     - .06 * max(0., abs(u - .5) * 2 - .7) / .3)       # the corners pulled up by the ties
    notch = [(c, R.uniform(.012, .026), R.uniform(.04, .09)) for c in sorted(R.uniform(.06, .94) for _ in range(int(round(6 * t * w / 3))))]
    def h_at(u):
        h = hem(u)
        for c, nw, dp in notch:
            if abs(u - c) < nw: h -= dp * (1 - abs(u - c) / nw) ** .7
        return max(h, .05)
    def val(u, v):
        x, y0, z0 = surf(u, 0.)
        fold = .02 * (.5 + .5 * math.sin(u * 31. + ph[7])) * math.sin(math.pi * min(1., v * 1.4))
        return (x, y0 - .003 - .022 * v * v - fold, z0 - h_at(u) * v)
    sheet('Stall_Valance', int(30 * w), 6, val, P['canvas'], solid=.004, grain='x')
    for i, (c, nw, dp) in enumerate(notch[::2][:3]):    # loose strips hanging from a notch's edge
        x, y, z = val(c + nw * .9, 1.)
        L = R.uniform(.05, .09)
        def strip(u, v, x=x, y=y, z=z, L=L, i=i):
            return (x + (u - .5) * .018 + .008 * v * math.sin(i * 2. + 1.), y - .01 * v * v, z + .016 - (L + .012) * v)   # starts 16 mm up inside the hem
        sheet('Stall_Valance_Strip', 2, 4, strip, P['canvas'], solid=.003, grain='z', detail=1)
    # patches sewn over worn spots, following the canvas a few millimetres proud
    for j, (pu, pv, du, dv) in enumerate(VAR['patches']):
        def patch(u, v, pu=pu, pv=pv, du=du, dv=dv, j=j):       # cut by hand: a little askew, the corners rounded off unevenly
            k = 1 - 2 * (j % 2)
            x, y, z = surf(pu + du * u + .015 * v * k, pv + dv * v - .02 * u * k)
            return (x, y, z + .005)
        def keep(u, v, j=j):
            a = math.atan2(v - .5, u - .5)
            return (abs(u - .5) * 2) ** 2.2 + (abs(v - .5) * 2) ** 2.2 < 1.2 + .22 * math.sin(a * 3 + j * 2.) + .1 * math.sin(a * 7 + j)
        sheet('Stall_Patch', 12, 12, patch, P['patch' if j % 2 == 0 else 'patch2'], solid=.002, keep=keep, grain='x', detail=1)
    # cords tying the canvas down to the bars at the four corners and the middle of the front
    for (x, y) in ((-xs, yb0), (xs, yb0), (-xs, yb1), (xs, yb1), (0., yb0)):
        q = surf((x - X0) / (X1 - X0), (y - Y0) / (Y1 - Y0)); zb = ZF if y < 0 else ZB; sg = -1 if y < 0 else 1
        pts = [(x - .03, y - sg * .02, q[2] + .003), (x - .01, y + sg * (BAR_R + .008), zb + .01), (x + .01, y + sg * (BAR_R + .006), zb - .02),
               (x + .02, y - sg * .01, zb - BAR_R - .006), (x + .03, y - sg * (BAR_R + .006), zb - .005)]
        rope('Canvas_Tie', pts, .0045, P['twine'], detail=1, uvw=.5)


# ------------------------------------------------------------------ the table: bamboo frame, plank top, plank shelf
TABLE = None


def table(P, R):
    global TABLE
    px, py = dims()
    tw, t0 = 2 * px - .24, -py + .06
    t1, ht = t0 + .68, .78
    TABLE = (-tw / 2, tw / 2, t0, t1, ht)
    lr = .034
    lx, ly0, ly1 = tw / 2 - .07, t0 + .06, t1 - .06
    top_z = ht - .03                                   # underside of the top planks
    rr = .025
    for x in (-lx, lx):
        for y in (ly0, ly1):
            culm('Table_Leg', (x, y, 0.), (x, y, top_z - 2 * rr + .004), lr, P, R, node_step=.3)
    # top rails along y lying on the leg ends (the planks lie on them), bound to each leg
    for x in (-lx, lx):
        culm('Table_Rail', (x, ly0 - .09, top_z - rr), (x, ly1 + .09, top_z - rr), rr, P, R, node_step=.4, grain='y', node_name='Rail_Node')
        for y in (ly0, ly1):
            wraps(P, (x, y, top_z - rr), (0, 1, 0), rr + .002, n=5)
            wraps(P, (x, y, top_z - 2 * rr - .02), (0, 0, 1), lr + .002, n=3)
    # shelf rails along y lashed to the outside of the legs, cross rails along x lying on them
    xo = lx + lr + rr - .004; zl = .3
    for x in (-xo, xo):
        culm('Table_Rail', (x, ly0 - .07, zl), (x, ly1 + .07, zl), rr, P, R, node_step=.4, grain='y', node_name='Rail_Node')
        for y in (ly0, ly1):
            wraps(P, (x, y + (-.06 if y < ly0 + .01 else .06), zl), (0, 1, 0), rr + .002, n=3)
    # two flat battens across them (front and back, inside the legs), the shelf slats lying on the battens
    for y in (ly0 + .075, ly1 - .075):
        box('Shelf_Batten', (0., y, zl + rr + .0125 - .002), (2 * xo, .06, .025), P['table'], bevel=.003, seg=1, grain='x')
    S['shelf_z'] = zl + rr + .025 - .002
    # the top: three planks laid on the end rails, a little uneven
    n, gap = 3, .004; pw = (t1 - t0 - (n - 1) * gap) / n       # gap under 5 mm: each plank's long edges sit next to its neighbour's
    for i in range(n):
        y = t0 + pw / 2 + i * (pw + gap)
        box('Table_Plank', (R.uniform(-.008, .008), y, top_z + .016 + R.uniform(0, .0015)), (tw + R.uniform(-.015, .015), pw, .032), P['table'],
            bevel=.005, seg=2, grain='x', rot=(0, 0, R.uniform(-.0015, .0015)))
    # bamboo edging along the front and back of the top (concept 3), lying on the ends of the top rails against the plank edges, bound at both ends
    er = .02
    for y in (t0 - er + .002, t1 + er - .002):
        culm('Table_Edge', (-tw / 2 - .03, y, top_z + er - .006), (tw / 2 + .03, y, top_z + er - .006), er, P, R, node_step=.38, grain='x', node_name='Rail_Node')
        for x in (-lx, lx):
            wraps(P, (x + (.05 if x < 0 else -.05), y, top_z + er - .006), (1, 0, 0), er + .002, n=4)
    # the shelf: short slats across the two battens (front to back), between the legs
    xa = lx - lr - .012; sw = .085; n = int((2 * xa - sw) / .13) + 1
    for k in range(n):
        x = -xa + sw / 2 + k * (2 * xa - sw) / (n - 1)
        box('Shelf_Slat', (x, (ly0 + ly1) / 2 + R.uniform(-.004, .004), S['shelf_z'] + .011 - .001), (sw - .012, ly1 - ly0 - .1, .022), P['table'],
            bevel=.003, seg=1, grain='y', rot=(0, 0, R.uniform(-.008, .008)))
    # a low stool for the stallholder behind the table
    sx, sy = tw / 2 - .4, t1 + .4
    with xf(T(sx, sy, 0.) @ RZ(.12)):
        box('Stool_Top', (0., 0., .405), (.36, .22, .03), P['table'], bevel=.004, seg=2, grain='x')
        for x in (-.14, .14):
            for y in (-.07, .07):
                box('Stool_Leg', (x, y, .195), (.04, .04, .39), P['table'], bevel=.004, seg=1, grain='z')
        for y in (-.07, .07):
            box('Stool_Rail', (0., y, .12), (.24, .025, .03), P['table'], bevel=.003, seg=1, grain='x')
    S['stool'] = (sx, sy)
    return TABLE


# ------------------------------------------------------------------ hanging loops and sockets
def loops(P, R):
    px, py = dims()
    y = S['bar_y'][0]
    for i, x in enumerate((-.55 / 1.2 * px, .1 / 1.2 * px, .75 / 1.2 * px)):
        L = .3 + .06 * R.random()          # long enough that what hangs on it shows below the valance
        rope('Hang_Loop', [(x - .025, y + BAR_R * .6, ZF + BAR_R + .002), (x - .01, y - BAR_R - .006, ZF + .01), (x, y - BAR_R - .004, ZF - BAR_R - .01),
                           (x + .004, y - .012, ZF - L)], .004, P['twine'], detail=1, uvw=.5)
        torus('Hang_Loop_Ring', (x + .004, y - .012, ZF - L - .016), .018, .0042, P['twine'], rot=(0, math.pi / 2, 0), major=14, minor=4, detail=1, uvw=.5)
        socket(f'Socket_Hang_{i}', (x + .004, y - .012, ZF - L - .034))


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    for x, y, zt, lean in S['poles']:
        prism(x - .07, x + .07, y - .07, y + .07, 0., zt)
    x0, x1, y0, y1, ht = TABLE
    prism(x0 - .01, x1 + .01, y0 - .01, y1 + .01, 0., ht + .25)        # table: chest high so nothing is stood on it
    sx, sy = S['stool']
    prism(sx - .22, sx + .22, sy - .16, sy + .16, 0., .55)             # stool
    return V, F


def build_ms01(P, v='A'):
    global VAR
    VAR = VARIANTS[v]
    R = random.Random(VAR['seed'])
    px, py = dims()
    frame(P, R)
    canvas(P, R)
    table(P, R)
    loops(P, R)
    x0, x1, y0, y1, ht = TABLE
    for i, x in enumerate((x0 + .45 / 2.16 * (x1 - x0), (x0 + x1) / 2, x1 - .45 / 2.16 * (x1 - x0))):
        socket(f'Socket_Table_{i}', (x, (y0 + y1) / 2, ht))
    socket('Socket_Shelf', (0., (y0 + y1) / 2, S['shelf_z'] + .021))
    socket('Socket_Scale', (-px + .3, S['bar_y'][0] - BAR_R, ZF - .04))
    socket('Socket_Vendor', (0., y1 + .4, 0.))
    socket('Socket_Customer', (0., -py - .8, 0.), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision()
    S['prop'] = dict(kind='mstall')


def note(v):
    V = VARIANTS[v]; c = CLOTH_ZH[V['cloth']]; n = len(V['patches'])
    worn = '；這件用得最久：布更白、污漬更多、下緣破得更厲害' if V.get('worn') else ''
    return (f'布篷攤 {v}（{V["w"]:g} × {V["d"]:g} m，{c}；概念圖 3 左右兩側、概念圖 1）：四根粗的老竹竿直接插在地上，竿頭高出竹框；前橫桿、較高的後橫桿綁在竹竿外側，'
            '兩側橫桿與中間一根椽架在上面，每個接點都用麻繩纏綁。'
            f'褪色的{c}布鬆鬆蓋在竹框上，在橫桿之間下垂，兩側垂過側桿；前緣翻過前橫桿垂下，下緣磨破成不規則的缺口、掛著幾條鬆脫的布條；補了 {n} 塊{worn}；'
            '四個角和前橫桿中間用麻繩綁住。布篷下一張竹框木板桌（三塊桌板、前後緣竹壓邊，下層一排板條架），桌後一張小板凳給攤主坐。前橫桿下三個麻繩吊環掛貨，左前方是掛秤的位置。'
            '桌上的貨（ST01、BK01）、掛串（YP08）和秤（MK01）是別的件，這裡只有接口。碰撞：四根竹竿、桌子（加高到胸口，不讓人站上去）、板凳；布篷下可以走。')


def register(ASSETS):
    for v, V in VARIANTS.items():
        w, d = V['w'], V['d']
        yf = -1.06 if v == 'A' else round(-(d / 2 - .2) - (POLE_R + BAR_R - .004) - .18, 2)
        ASSETS[f'MS01_ClothStall_{v}'] = dict(
            zh=f'布篷攤 {v}（{w:g} × {d:g} m，{CLOTH_ZH[V["cloth"]]}{"，舊補" if V.get("worn") else ""}）', kind='mstall', cond='diligent',
            palette=(lambda v=v: palette(v)), build=(lambda P, v=v: build_ms01(P, v)),
            limit=(w, d, 2.8), tex=2048, ver='v001', box=((-w / 2, yf, 0.), (w / 2, d / 2, 2.8)), ref='MS01/MS01-concept3', slot='A1_QingxiVillage_MarketStall',
            minTier='standard', clamp_max=.03, uv_shape='CONVEX', atlases={'Main': ['Main', 'Detail_Small']}, hidden_uvw_scale=.25,
            origin='centre of the footprint at ground level, front (the customers\' side) -Y',
            method='procedural mesh construction (art/source/village-houses-b/ms_stall.py: bamboo frame with hemp lashings, draped canvas sheets, '
                   'bamboo-framed plank table); procedural shaders baked to one 2048 atlas (Main), one material',
            reference='art/references/MS01/ (crops of A1_concept_3_landmark left and right foreground stalls; sizes from the work pack)',
            based_on='new piece (work pack 2026-11-28 MS01); canvas, bamboo and hemp shaders shared with VH04 (cr_mats.canvas, mk_mats.bamboo, mk_mats.hemp)'
                     + ('' if v == 'A' else '; same build as MS01_ClothStall_A with its own size, cloth, patches, wear and seed'),
            note=note(v))


# ------------------------------------------------------------------ measured checks
def mstall_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    col = _bvh([S['collision_obj']]) if S.get('collision_obj') else None
    px, py = dims()
    x0, x1, y0, y1, ht = TABLE
    xs = S['xs']
    down = lambda x, y, z=6.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    over = [down(x, (y0 + y1) / 2) for x in (-.58 * px, .05, .58 * px)]
    check('canopy_over_table', all(o is not None and 1.95 < o < 2.6 for o in over), {'canopy_m': over})
    mid = down(xs / 2, 0.); over_bar = down(xs, 0.)
    check('canvas_sags_between_bars', mid is not None and over_bar is not None and over_bar - mid > .06, {'bay_middle_m': mid, 'over_side_bar_m': over_bar})
    heads = {}
    for x in (-.75 * px, -.1, .67 * px):
        h = body((x, -6., 1.8), (0, 1, 0)); heads[x] = round(h[0].y, 3) if h else None
    check('head_room_1_8m_under_front', all(v is None or v > y0 for v in heads.values()), {'first_hit_y_m_at_1.8m': heads})
    tt = down(.3, (y0 + y1) / 2, 1.5)
    check('table_height', tt is not None and abs(tt - ht) < .02, {'table_top_m': tt, 'design_m': ht})
    hits = []
    for x, y, zt, lean in S['poles']:
        h = body((x, y - 3. if y < 0 else y + 3., 1.2), (0, 1 if y < 0 else -1, 0))
        hits.append(round(h[0].y, 3) if h else None)
    check('four_poles', all(h is not None and abs(abs(h) - abs(y)) < .07 for h, (x, y, zt, l) in zip(hits, S['poles'])), {'pole_face_y_m': hits})
    out = {'canopy_m': over, 'table_top_m': tt}
    if col:
        blk = col((0., -3., .5), (0, 1, 0)); behind = col((-.5, y1 + .2, 2.), (0, 0, -1))
        check('collision_table_blocks_aisle_free', blk is not None and abs(blk[0].y - (y0 - .01)) < .02 and behind is None,
              {'table_front_collision_y_m': round(blk[0].y, 3) if blk else None, 'behind_table_free': behind is None})
    return out
