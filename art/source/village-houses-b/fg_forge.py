"""FG01 workshop forge shed (work pack 2026-11-28 B-150h, batch A; one, south of the training ground at (18, -12)).

Concept: docs/execution/2026-11-28/images/A1_concept_1_overview.png, lower right: an open timber shed under a tiled roof, a round stone forge
with a glowing arched mouth, an anvil, a woodpile at the shed's edge. Footprint 5 x 4 m, 3.5 m high. Origin: centre of the footprint at
ground level, front (the open side the smith works from) -Y.

The shed: six posts on stone pads, eave beams front and back, three tie beams with king posts, a ridge purlin and two side purlins,
common rafters under the roof boards; the VL tile roof on the VH roof curve (vh_roof.py), kept low (3.5 m limit) and cut round the
chimney, with a mortar apron where the chimney comes through. Open on all four sides.
The forge (back left, rebuilt 2026-11-29 after concept 1): a two-tier round stone forge. A low oval hearth platform of grey-brown
rubble in courses (0.6 m) with flat ledge stones round its top; on the ledge in front, a fire pit ringed with rounded stones, a glowing
coal bed and eight tongues of flame; set back on the platform, a domed oval hood stepping in course by course to a round stone chimney
through the roof. The hood's arched mouth opens over the pit, with a ring of tapered voussoirs and a proud keystone; the chamber is cut
through the mortar core (sooted faces). Glow is baked into the Main and Stone atlases' Emission maps; the game sets its strength.
The coal follows the RS02 smithy rework (art/source/village-reskin-b/rs02_props.py); the anvil on its log stump (with the hammer), the
box bellows and the fire hook are rs02_props' own parts, placed here.
Around it: a plank quench trough with iron bands and water, a tool rack (tongs on hooks, hammers and a set hammer on the shelf), a
basket of charcoal by the forge, a stack of split firewood along the right edge under the eave.
"""
import math, random, sys
from pathlib import Path
import bmesh
from mathutils import Vector, Matrix
from ti_core import S, box, cyl, mesh, torus, socket, xf, T, RZ, RX
from cr_parts import rbox
import ti_core
import fr_parts as FP
import vl_mats
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
from vh_court import along, bamboo_basket
from vh_yard import settle

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'village-reskin-b'))
import rs02_props as RS          # noqa: E402  (its parts run on this kit's ti_core: the reskin build puts village-houses-b first on the path too)

# ------------------------------------------------------------------ layout (metres)
PX, PY = 2.1, 1.55                                     # post centre lines
POST = .16
BEAM0, BEAM1 = 1.95, 2.1                               # eave beams (front and back) on the posts
TIE0, TIE1 = 2.1, 2.24                                 # tie beams across, on the eave beams
ROOF = dict(z0=2.3, rise=.82, depth_front=1.9, depth_back=1.9, xh=2.2, lift_eave=.12, lift_end=.05)
FLOOR = .03
# forge body, fire mouth, hood, chimney
FX0, FX1, FY0, FY1 = -2.16, -.84, .36, 1.44                # the forge's footprint (its hearth platform)
FZ0 = FLOOR; NC = 14; H = .08; FZ1 = FZ0 + NC * H     # 1.15
MX, MR, RING = -1.5, .24, .12
HEARTH = .6                                             # top of the hearth platform: the ledge, the fire pit
ZS = HEARTH + .2                                        # springing of the hood's mouth
CX0, CX1, CY0, CY1 = -1.72, -1.28, .78, 1.22                # square round the round chimney (roof hole, purlin and rafter gaps)
ZH, ZC = 1.6, 3.45
JT, DEP, LNOM = .012, .035, .25
# the rest
TROUGH = (1.3, 1.95, -.78, -.3)
RACK_X = (.3, 1.85)
WOOD_X = 2.0


def palette():
    P = vl_mats.palette('diligent')
    vw.apply(P, 'diligent')
    P['roof'] = RF.roof_material()
    cm = __import__('cr_mats'); tm = __import__('ti_mats'); mk = __import__('mk_mats')
    # forge field stone (concept 1: a grey-brown rubble forge, blackened round the mouth and at the chimney top)
    P['forge_stone'] = [cm.stone('Forge_Stone_Grey', light=(.2, .195, .18), dark=(.07, .068, .062), ochre=(.17, .14, .1), moss=0., lichen=.25, crack=.55),
                        cm.stone('Forge_Stone_Blue', light=(.16, .17, .17), dark=(.055, .06, .06), ochre=(.13, .12, .1), moss=0., lichen=.2, crack=.5),
                        cm.stone('Forge_Stone_Warm', light=(.2, .17, .14), dark=(.075, .062, .05), ochre=(.21, .15, .09), moss=0., lichen=.2, crack=.5)]
    P['forge_clay'] = cm.stone('Forge_Clay_Mortar', light=(.19, .16, .12), dark=(.08, .066, .052), ochre=(.2, .14, .08), moss=0., lichen=0., crack=.7)   # packed clay between the stones
    P['forge_soot_stone'] = cm.stone('Forge_Stone_Sooted', light=(.07, .062, .056), dark=(.02, .018, .016), ochre=(.06, .04, .03), moss=0., lichen=0., crack=.45)
    P['flame'] = tm.flame('Forge_Flame', 'Main', inner=(1., .58, .16), outer=(.93, .24, .035)); tm.set_emission(P['flame'], 1.4)   # orange, not blown out to white
    P['forged_iron'] = mk.cast_iron('Forged_Iron')
    P['charcoal'] = tm.plain('Charcoal_Lump', (.016, .014, .012), rough=.95, noise=.5, bump=.3)
    P['water'] = tm.plain('Quench_Water', (.012, .017, .017), rough=.08, noise=.05, bump=0.)
    P['floor'] = cm.packed_earth('Shed_Floor', dark=(.035, .028, .022), light=(.13, .1, .07), moss=0.)
    P['apron'] = cm.stone('Chimney_Apron_Mortar', light=(.3, .29, .26), dark=(.13, .12, .11), ochre=(.2, .18, .14), moss=.1, lichen=.2, crack=.5)
    P['weave_basket'] = mk.weave('Basket_Weave', (.34, .24, .115), (.13, .088, .042), reed=.016, block=.03, plain=True, green_cast=.04, wobble=.004)
    P['hoop'] = mk.bamboo('Split_Bamboo_Hoop', green=(.09, .085, .05), straw=(.3, .24, .14))
    P['twine'] = mk.hemp('Hemp_Twine', (.2, .14, .065), twist=220.0)
    RS.palette_extra_smithy(P)
    return P


# ------------------------------------------------------------------ the shed frame
def under(x, y):
    return VR.under(x, y)


def frame(P, R):
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            x, y = sx * PX, sy * PY
            rbox('Post_Pad', (x, y, .06), (.34, .34, .12), P['stone'][(sx + sy) % 2], r=.02, amp=.005, freq=3., hew=1, chips=1, seed=10 + sx * 3 + sy, div=.25, flat='zZ', group='Stone')
            box('Post', (x, y, (.12 + BEAM0) / 2), (POST, POST, BEAM0 - .12 + .002), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
    for sy in (-1, 1):
        box('Eave_Beam', (0., sy * PY, (BEAM0 + BEAM1) / 2), (2 * PX + .36, .17, BEAM1 - BEAM0), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
        # blocks between the beam and the roof boards (the gap left by the curve) every post and between
        for x in (-PX, -PX / 2, 0., PX / 2, PX):
            zt = under(x, sy * PY)
            if zt - BEAM1 > .03:
                box('Eave_Block', (x, sy * PY, (BEAM1 + zt) / 2), (.12, .12, zt - BEAM1 + .004), P['timber'], bevel=.008, seg=1, group='Wood', grain='z')
    zr = under(0., 0.)
    for x in (-PX, 0., PX):
        box('Tie_Beam', (x, 0., (TIE0 + TIE1) / 2), (.15, 2 * PY + .1, TIE1 - TIE0), P['timber'], bevel=.012, seg=2, group='Wood', grain='y')
        box('King_Post', (x, 0., (TIE1 + zr - .14) / 2), (.12, .12, zr - .14 - TIE1 + .002), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
        for sy in (-1, 1):
            yp = sy * .95; zp = under(x, yp) - .12
            box('Purlin_Strut', (x, yp, (TIE1 + zp) / 2), (.1, .1, zp - TIE1 + .002), P['timber'], bevel=.008, seg=1, group='Wood', grain='z')
    # ridge purlin and side purlins (the back one stops either side of the chimney, a trimmer between)
    RF.sweep_box('Ridge_Purlin', [(x, 0., under(x, 0.) - .07) for x in [-2.35 + 4.7 * j / 12 for j in range(13)]], .14, .14, P['timber'], group='Wood', grain='x')
    for sy in (-1, 1):
        yp = sy * .95
        spans = [(-2.35, 2.35)] if sy < 0 else [(-2.35, CX0 - .06), (CX1 + .06, 2.35)]
        for a, b in spans:
            n = max(2, int((b - a) / .4))
            RF.sweep_box('Side_Purlin', [(a + (b - a) * j / n, yp, under(a + (b - a) * j / n, yp) - .06) for j in range(n + 1)], .12, .12, P['timber'], group='Wood', grain='x')
    # common rafters under the boards, every 0.45 m, from the ridge to the eave beam (none through the chimney)
    for side in (-1, 1):
        x = -2.25
        while x <= 2.26:
            if not (side == 1 and CX0 - .1 < x < CX1 + .1) and min(abs(x - k) for k in (-PX, 0., PX)) > .12:
                ys = [side * (.08 + (ROOF['depth_front'] - .06 - .08) * j / 12) for j in range(13)]
                RF.sweep_box('Rafter', [(x, y, under(x, y) - .03) for y in ys], .06, .06, P['timber'], group='Wood', grain='y', detail=1)
            x += .45


def roof(P):
    cx0, cx1 = CX0 - .1, CX1 + .1; cy0, cy1 = CY0 - .1, CY1 + .1
    D = ROOF['depth_back']
    def hole(side, x, k):
        return side == 1 and cx0 < x < cx1 and any(cy0 < t * D < cy1 for t in RF.course_t(k))
    def cut(side, x, t):
        return side == 1 and CX0 - .02 < x < CX1 + .02 and CY0 - .02 < t * D < CY1 + .02
    def cell(kind, side, x, k, r):
        roll = 4 if kind == 'roll' else 0
        if side == 1 and CX0 - .6 < x < CX1 + .6 and k > 4 and r < .5: return 3 + roll     # tiles round the chimney: soot-darkened newer ones
        # an old working shed (concept 1 lower right): moss thick along the eaves of both slopes, patches higher up, more at the gable ends
        if k < 4 and r < .56 or k < 8 and r < .33 or k < 12 and r < .18 or r < .1: return 2 + roll
        if abs(x) > 1.7 and r < .45: return 2 + roll
        if r > .93: return 3 + roll
        return (0 if r < .55 else 1) + roll
    for side in (-1, 1):
        RF.tiles(P, side, hole=hole, cell=cell)
        VR.underlay(P, side, cut=cut)
        VR.eave_caps(P, side)
    VR.ridge(P); VR.barge_boards(P)                     # no VR.eave_rafters: frame() runs the shed's own rafters out to the eaves
    # mortar apron round the chimney where it comes through the tiles: round inside (hugging the stones), a rounded square outside
    n = 32; V, F = [], []
    top = lambda x, y: VR.z(x, abs(y) / D) + RF.ROLL_BASE + RF.ROLL_H + RF.LIFT + .015
    cx, cy = (CX0 + CX1) / 2, (CY0 + CY1) / 2; ri = radii(top(cx, cy))[0] + .016; ao = (CX1 - CX0) / 2 + .2
    ring_o, ring_i = [], []
    for j in range(n):
        a = math.tau * j / n; c, s_ = math.cos(a), math.sin(a)
        e = ao / (abs(c) ** 4 + abs(s_) ** 4) ** .25
        ring_o.append((cx + e * c, cy + e * s_)); ring_i.append((cx + ri * c, cy + ri * s_))
    k = n
    for ring, dz in ((ring_o, -.03), (ring_i, .03), (ring_i, -.2), (ring_o, -.2)):
        V += [(x, y, top(x, y) + dz) for x, y in ring]
    for q in range(4):
        a, b = q * k, ((q + 1) % 4) * k
        F += [(a + j, a + (j + 1) % k, b + (j + 1) % k, b + j) for j in range(k)]
    o = mesh('Chimney_Apron', V, F, P['apron'], group='Stone', grain='x', uvw=.8)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()


# ------------------------------------------------------------------ the forge
# A round stone forge after concept 1 (lower right), in two tiers: a low round hearth platform of small rubble with a ledge of flat cap
# stones running round its front, a fire pit ringed with stones on the ledge; set back on the platform a tall stone hood, domed, with an
# arched mouth over the pit, stepping in to a round stone chimney through the roof. Face stones in courses follow each oval (tilted to
# the hood's slope), on a packed clay core.
PCX, PCY, PRX, PRY = MX, .9, .64, .52               # hearth platform: plan centre and half axes
HCX, HCY, HRX, HRY = MX, 1.0, .5, .42               # hood at its foot (on the platform), set back
FCX, FCY = HCX, HCY                                 # chimney centre (= hood centre)
HD = 1.08                                           # hood: straight (slight batter) up to here, then the dome
PIT = (MX, .7, .15)                                 # fire pit on the ledge: centre x, y and inner radius
CHB = 1.3                                           # back of the fire chamber (inside the hood)
SD = .1                                             # face stone depth


def p_radii(z):
    s = 1.03 - .03 * (z - FZ0) / (HEARTH - FZ0)
    return PRX * s, PRY * s


def radii(z):
    """(rx, ry) of the hood's outer face at height z: a slight batter, the dome, then the round chimney."""
    if z <= HD:
        s = 1.04 - .04 * (z - HEARTH) / (HD - HEARTH)
    elif z <= ZH:
        t = (z - HD) / (ZH - HD); s = math.sqrt(1 - .78 * t * t)
    else:
        r = .19 - .02 * (z - ZH) / (ZC - ZH); return r, r
    return HRX * s, HRY * s


def slope(fn, z):
    e = .01; return (fn(z + e)[0] - fn(z - e)[0]) / (2 * e)


def front_y(x, z):
    rx, ry = radii(z); u = min(abs(x - HCX) / rx, .999)
    return HCY - ry * math.sqrt(1 - u * u)


def arch_half(z):
    """Half width kept clear in a hood course starting at z: the jambs below the springing, the voussoir ring above."""
    if z < ZS - 1e-6: return MR + .004
    dz = z - ZS; Ro = MR + RING + .012
    return math.sqrt(Ro * Ro - dz * dz) if dz < Ro else 0.


def courses(spans):
    out = []
    for a, b, lo, hi in spans:
        n = max(1, round((b - a) / ((lo + hi) / 2)))
        cuts = [a + (b - a) * i / n for i in range(n + 1)]
        for i in range(1, n): cuts[i] += (b - a) / n * random.Random(f'c{a}{i}').uniform(-.12, .12)
        out += list(zip(cuts, cuts[1:]))
    return out


def ring_param(rx, ry):
    th = [2 * math.pi * i / 720 - math.pi / 2 for i in range(721)]
    pts = [(rx * math.cos(t), ry * math.sin(t)) for t in th]
    L = [0.]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    def theta(s):                                       # arc length from the front (-y) -> angle
        s %= L[-1]
        for i in range(1, len(L)):
            if L[i] >= s: return th[i - 1] + (th[i] - th[i - 1]) * (s - L[i - 1]) / max(L[i] - L[i - 1], 1e-9)
        return th[-1]
    def arclen(t):
        u = ((t + math.pi / 2) % (2 * math.pi)) / (2 * math.pi) * 720; i = min(int(u), 719)
        return L[i] + (L[i + 1] - L[i]) * (u - i)
    return theta, arclen, L[-1]


class Rubble:
    def __init__(self, P, R):
        self.P, self.R, self.n = P, R, 0

    def ring(self, cx, cy, fn, z0, z1, c, half=0., hot=lambda p, nrm: False, Lt=(.15, .25), depth=SD, skip=None):
        """One course of face stones round the oval fn(z) about (cx, cy), from z0 to z1; half > 0 leaves the front open that wide."""
        P, R = self.P, self.R
        zm = (z0 + z1) / 2; rx, ry = fn(zm); h = z1 - z0
        theta, arclen, Ltot = ring_param(rx, ry)
        if half > 0:
            s0 = arclen(-math.acos(min(half / rx, 1.))); s1 = arclen(-math.acos(-min(half / rx, 1.)))      # right jamb round the back to the left jamb
            if s1 <= s0: s1 += Ltot
        else:
            s0 = R.uniform(0, .2) + (c % 2) * .09; s1 = s0 + Ltot
        tilt = math.atan(-slope(fn, zm))
        s = s0
        while s1 - s > .05:
            Ls = R.uniform(*Lt)
            if s1 - s - Ls < Lt[0] * .7: Ls = s1 - s
            a, b = theta(s), theta(s + Ls); s += Ls
            pa = Vector((cx + rx * math.cos(a), cy + ry * math.sin(a), zm)); pb = Vector((cx + rx * math.cos(b), cy + ry * math.sin(b), zm))
            tmid = (a + b) / 2 if b > a else (a + b + 2 * math.pi) / 2
            nrm = Vector((math.cos(tmid) / rx, math.sin(tmid) / ry, 0.)).normalized()
            if skip and skip((pa + pb) / 2): continue
            nt = (nrm * math.cos(tilt) + Vector((0, 0, 1)) * math.sin(tilt)).normalized()
            t_ = (pb - pa).normalized(); zz = nt.cross(t_)
            if zz.z < 0: t_ = -t_; zz = nt.cross(t_)
            # each stone a little askew: proud by 0-20 mm, turned and tipped a few degrees (hand-laid rubble, not a lathe)
            M3 = (Matrix((t_, -nt, zz)).transposed() @ Matrix.Rotation(R.uniform(-.06, .06), 3, 'Z') @ Matrix.Rotation(R.uniform(-.05, .05), 3, 'X')
                  @ Matrix.Rotation(R.uniform(-.04, .04), 3, 'Y'))
            d = depth + R.uniform(0, .03)
            ctr = (pa + pb) / 2 + nt * (R.uniform(.002, .02) - d / 2) + Vector((0, 0, R.uniform(-.006, .006)))
            stones = P['forge_stone']
            mat = P['forge_soot_stone'] if hot(ctr, nrm) and R.random() < .85 else stones[R.choices(range(len(stones)), (4, 3, 2))[0]]
            hh = h - .014 - R.uniform(0, .012)
            rbox('Forge_Stone', tuple(ctr), ((pb - pa).length - .022, d, hh), mat, r=.006, amp=.009, freq=6., hew=3, chips=2,
                 seed=self.n * 3 + 7, div=.045, rot=tuple(M3.to_euler()), taper=(R.uniform(.9, 1.), 1.), group='Stone')
            self.n += 1


def inside_hood(p, m=0.):
    return ((p.x - HCX) / (HRX + m)) ** 2 + ((p.y - HCY) / (HRY + m)) ** 2 < 1.


def forge(P, R):
    clay, soot = P['forge_clay'], P['forge_soot']
    stones = P['forge_stone']; rb = Rubble(P, R)
    # packed clay cores: the platform (a flat-topped oval: its top is the ledge's clay bed and the fire pit's floor), the hood with the
    # chamber cut through its front (the cut faces take the soot), the chimney
    lathe = ti_core.lathe
    lathe('Forge_Platform_Core', [(0., FZ0)] + [(p_radii(FZ0 + (HEARTH - FZ0) * j / 6)[0] - .03, FZ0 + (HEARTH - FZ0) * j / 6) for j in range(7)] + [(0., HEARTH)],
          (PCX, PCY, 0.), clay, seg=48, scale=(1., PRY / PRX, 1.), group='Stone', uvw=.6)
    prof = [(0., HEARTH - .02)] + [(radii(HEARTH + (ZH - HEARTH) * j / 24)[0] - .03, HEARTH + (ZH - HEARTH) * j / 24) for j in range(25)] + [(0., ZH)]
    core = lathe('Forge_Core', prof, (HCX, HCY, 0.), clay, seg=48, scale=(1., HRY / HRX, 1.), group='Stone', uvw=.3)
    arc = [(MX + MR * math.cos(math.pi * t / 20), ZS + MR * math.sin(math.pi * t / 20)) for t in range(21)]
    tun = [(MX - MR, HEARTH - .005), (MX + MR, HEARTH - .005)] + arc
    y0 = HCY - HRY - .3
    cut = ti_core.extrude_profile('Forge_Chamber_Cut', tun, CHB - y0, soot, plane='xz', p=(0, (CHB + y0) / 2, 0), bevel=0, group='Stone')
    ti_core.boolean(core, cut)
    rc = lambda z: radii(z)[0] - .05
    lathe('Forge_Chimney_Core', [(0., ZH - .04), (rc(ZH - .04), ZH - .04), (rc(ZC - .1), ZC - .1), (0., ZC - .1)], (FCX, FCY, 0.), soot, seg=24, group='Stone', uvw=.3)
    # platform: small rubble in courses all round
    for c, (z0, z1) in enumerate(courses(((FZ0, HEARTH, .09, .11),))):
        rb.ring(PCX, PCY, p_radii, z0, z1, c, Lt=(.15, .26))
    # the ledge: flat cap stones round the platform's rim where the hood does not stand on it
    rx, ry = p_radii(HEARTH); theta, arclen, Ltot = ring_param(rx - .09, ry - .09); s = 0.; q = 0
    while s < Ltot - .05:
        Ls = min(R.uniform(.2, .3), Ltot - s); a, b = theta(s), theta(s + Ls); s += Ls
        tmid = (a + b) / 2 if b > a else (a + b + 2 * math.pi) / 2
        c = Vector((PCX + (rx - .09) * math.cos(tmid), PCY + (ry - .09) * math.sin(tmid), HEARTH + .025))
        if inside_hood(c, .06): continue
        pa = Vector((math.cos(a) * (rx - .09), math.sin(a) * (ry - .09), 0)); pb = Vector((math.cos(b) * (rx - .09), math.sin(b) * (ry - .09), 0))
        ang = math.atan2(pb.y - pa.y, pb.x - pa.x)
        rbox('Forge_Ledge_Stone', tuple(c), ((pb - pa).length - .02, .2, .05 + R.uniform(-.004, .006)), stones[q % 3], r=.006, amp=.006, freq=5., hew=2, chips=2,
             seed=400 + q, div=.05, rot=(0, 0, ang), flat='z', group='Stone')
        q += 1; rb.n += 1
    # the fire pit on the ledge, in front of the hood's mouth: a ring of rounded stones, the coal bed glowing inside, flames
    px, py, pr = PIT
    for k in range(11):
        a = math.tau * (k + .5) / 11 - math.pi / 2
        if math.sin(a) > .55: continue                        # the back of the ring is inside the mouth: open there
        rbox('Forge_Pit_Stone', (px + (pr + .035) * math.cos(a), py + (pr + .035) * math.sin(a), HEARTH + .038), (.09, .075, .076), P['forge_soot_stone'] if k % 3 else stones[1],
             r=.012, amp=.006, freq=6., hew=2, chips=1, seed=600 + k, div=.03, rot=(0, 0, a + math.pi / 2 + R.uniform(-.2, .2)), flat='z', group='Stone')
        rb.n += 1
    cyl('Forge_Coal_Bed', (px, py + .06, HEARTH + .012), pr + .02, .024, P['ember2'], verts=24, group='Stone', uvw=.3)
    box('Forge_Coal_Bed', (MX, (py + .2 + CHB) / 2, HEARTH + .01), (2 * MR - .03, CHB - py - .2, .02), P['ember2'], bevel=0., group='Stone', uvw=.3)
    coal_heap(P)
    flames(P)
    # hood: courses round the set-back oval, the mouth's front open below the arch
    hot = lambda p, nrm: (nrm.y < -.25 and math.hypot(p.x - MX, max(p.z - ZS, 0.)) < .45 + .3 * max(p.z - ZS, 0.)) or p.z > ZC - .45
    hs = courses(((HEARTH, ZS, .1, .12), (ZS, HD, .09, .11), (HD, ZH, .085, .1)))
    for c, (z0, z1) in enumerate(hs):
        rb.ring(HCX, HCY, radii, z0, z1, c, half=arch_half(z0), hot=hot, Lt=(.15, .25) if z1 < HD else (.13, .22))
    for c, (z0, z1) in enumerate(courses(((ZH, ZC, .09, .11),))):
        rb.ring(FCX, FCY, radii, z0, z1, c, hot=hot, Lt=(.13, .19), depth=.08)
    # voussoir ring round the mouth: dressed wedges whose faces sit on the hood's curve, a proud keystone
    nv = 11; gap = .014 / (MR + RING / 2)
    for q in range(nv):
        a0 = math.pi * q / nv + gap / 2; a1 = math.pi * (q + 1) / nv - gap / 2; key = q == nv // 2
        ro = MR + RING + (.035 if key else R.uniform(-.008, .012))
        am = (a0 + a1) / 2; rm = (MR + ro) / 2; xm, zm_ = MX + rm * math.cos(am), ZS + rm * math.sin(am)
        u = Vector((math.cos(am), 0., math.sin(am))); M3 = Matrix((Vector((math.sin(am), 0., -math.cos(am))), Vector((0., 1., 0.)), u)).transposed()
        dep = .18; yf = front_y(xm, zm_) - (.03 if key else R.uniform(.008, .02))
        rbox('Forge_Voussoir', (xm, yf + dep / 2, zm_), (MR * (a1 - a0), dep, ro - MR), P['forge_soot_stone'] if R.random() < .7 else stones[1],
             r=.006, amp=.006, freq=5., hew=2, chips=1, seed=500 + q, div=.05, rot=tuple(M3.to_euler()), taper=(ro / MR, 1.), flat='z', group='Stone', grain='x')
        rb.n += 1
    # a flat cap ring where the dome meets the chimney
    rx, ry = radii(ZH)
    for q in range(8):
        a = math.tau * (q + .5) / 8
        rbox('Forge_Cap_Stone', (FCX + (rx - .05) * math.cos(a), FCY + (ry - .05) * math.sin(a), ZH - .01 + (.004 if q % 2 else -.003)), (.19, .15, .05), stones[q % 3],
             r=.006, amp=.006, freq=5., hew=2, chips=2, seed=300 + q, div=.05, rot=(0, 0, a + math.pi / 2), flat='zZ', group='Stone')
        rb.n += 1
    return rb.n


def flame(P, name, base, h, r, lean, seed):
    """One tongue of flame: a flattened teardrop rising from the coal, bending and licking sideways."""
    R = random.Random(seed); prof = [(0., 0.), (.85, .06), (1., .18), (.9, .34), (.62, .55), (.36, .74), (.15, .9), (0., 1.)]
    ph = R.uniform(0, 6.3); amp = R.uniform(.25, .45)
    V, F, rings = [], [], []; seg = 10
    for rr, zz in prof:
        cx = base[0] + lean * h * zz * zz + amp * r * math.sin(ph + zz * 7.) * zz; cz = base[2] + zz * h
        if rr == 0.:
            rings.append([len(V)]); V.append((cx, base[1], cz)); continue
        ring = []
        for j in range(seg):
            a = math.tau * j / seg
            wob = 1 + .18 * math.sin(3 * a + ph + zz * 5.)
            ring.append(len(V)); V.append((cx + r * rr * wob * math.cos(a), base[1] + r * rr * .5 * math.sin(a), cz + R.uniform(-.004, .004)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1: F += [(A[0], B[(j + 1) % seg], B[j]) for j in range(seg)]
        elif len(B) == 1: F += [(A[j], A[(j + 1) % seg], B[0]) for j in range(seg)]
        else: F += [(A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j]) for j in range(seg)]
    o = mesh(name, V, F, P['flame'], smooth=True, group='Main', grain='z')
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()


def flames(P):
    # a big fire in the pit (concept 1: the brightest thing in the shed), the tallest tongues at the back under the arch
    px, py, pr = PIT
    for k, (dx, dy, h, r, lean) in enumerate(((0., .07, .34, .1, .04), (-.09, .1, .3, .08, -.12), (.1, .06, .32, .085, .1), (-.04, -.06, .2, .07, .08),
                                              (.06, .14, .26, .07, -.06), (-.12, -.02, .16, .06, .12), (.12, -.03, .15, .055, -.1), (0., .18, .3, .08, .02))):
        flame(P, 'Forge_Flame', (px + dx, py + dy, HEARTH + .03), h, r, lean, 40 + k)


def coal_heap(P, n=40):
    R = random.Random(1128); px, py, pr = PIT
    for q in range(n):
        a = R.uniform(0, math.tau); rr = pr * math.sqrt(R.random()) * .95
        x = px + rr * math.cos(a); y = py + .04 + rr * math.sin(a) * 1.1
        d2 = rr * rr / (pr * pr)
        s = R.uniform(.028, .05)
        z = HEARTH + .024 + .07 * (1 - d2) - s * .45
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.)
        sx, sy, sz = (R.uniform(.8, 1.25) for _ in range(3))
        k = R.uniform(.86, 1.12)
        for v in bm.verts:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz * .8)) * s * k
        from mathutils import Euler
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((R.uniform(0, 6.3), R.uniform(0, 6.3), R.uniform(0, 6.3))).to_matrix())
        bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, z))
        V = [tuple(v.co) for v in bm.verts]; F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
        hot = R.random() < .9 - .5 * d2
        mesh('Forge_Ember_Coal' if hot else 'Forge_Coal', V, F, P['ember2'] if hot else P['charcoal'], group='Detail_Small', grain='z', detail=1)


# ------------------------------------------------------------------ rs02_props parts, placed (their source floor was z 0.18)
def rs02_parts(P):
    # the anvil's hardy and pritchel holes are boolean cuts: the cutters must sit in the same frame as the anvil
    bc, cc = RS._box_cutter, RS._cyl_cutter
    def at_frame(f):
        def g(*a, **k):
            o = f(*a, **k); o.matrix_world = S['M'][-1]; return o
        return g
    RS._box_cutter, RS._cyl_cutter = at_frame(bc), at_frame(cc)
    try:
        # RS02's anvil is 1.56 m heel to horn (a big shop anvil); here it is 0.65 of that in plan (1.0 m, stump 0.57 m across), heights kept
        with xf(T(.1025, .1375, FLOOR - .18) @ Matrix.Diagonal((.65, .65, 1., 1.))):     # centred (0.2, -0.35), the horn towards the trough
            RS.anvil(P); RS.stump(P)
    finally:
        RS._box_cutter, RS._cyl_cutter = bc, cc
    with xf(T(.05, .05, FLOOR - .18)):                     # box bellows right of the forge, nozzle into its side
        RS.bellows(P)
    # fire hook leaning on the hearth platform's front edge, right of the fire pit: foot on the floor, shaft resting on the rubble below the ledge
    fx = MX + .42; rx_, ry_ = p_radii(HEARTH - .03); ey = PCY - ry_ * math.sqrt(1 - ((fx - PCX) / rx_) ** 2) - .022
    hz = HEARTH - .03 - FLOOR; d = .3; lean = math.atan2(d, hz) - math.atan2(.098, .93)
    with xf(T(fx, ey - d, FLOOR) @ RX(-lean) @ T(1.13, -.17, -.19)):
        RS.poker(P)


# ------------------------------------------------------------------ quench trough, tool rack, charcoal, firewood
def tongs(P, name, p, a=0., L=.62, open_=.05, lay=False):
    """Blacksmith's tongs: two long reins crossing at a rivet, short curved jaws. Hung jaws down (lay=False) or laid flat."""
    with xf(T(*p) @ RZ(a) @ (RX(-math.pi / 2) if lay else T(0, 0, 0))):
        for s in (-1, 1):
            j0, rv, r1 = (0., 0., 0.), (s * .012, 0., .09), (s * open_ / 2, 0., L)
            along(name + '_Rein', rv, r1, .007, P['forged_iron'], verts=6, group='Main', grain='z', detail=1)
            along(name + '_Jaw', (-s * .01, 0., .005), rv, .01, P['forged_iron'], verts=6, group='Main', grain='z', detail=1)
        cyl(name + '_Rivet', (0., 0., .09), .014, .035, P['forged_iron'], axis='y', verts=10, detail=1, group='Main')


def trough(P):
    x0, x1, y0, y1 = TROUGH; h = .6; t = .045
    for xx in (x0 + .12, x1 - .12):
        box('Trough_Sleeper', (xx, (y0 + y1) / 2, FLOOR + .025), (.1, y1 - y0 + .06, .05), P['timber'], bevel=.006, seg=1, group='Wood', grain='y')
    z0 = FLOOR + .05
    box('Trough_Bottom', ((x0 + x1) / 2, (y0 + y1) / 2, z0 + t / 2), (x1 - x0, y1 - y0, t), P['plank'], bevel=.004, seg=1, group='Wood', grain='x')
    for yy in (y0 + t / 2, y1 - t / 2):
        box('Trough_Side', ((x0 + x1) / 2, yy, z0 + t + (h - t) / 2), (x1 - x0, t, h - t), P['plank'], bevel=.005, seg=1, group='Wood', grain='x', uvw=1.2)
    for xx in (x0 + t / 2, x1 - t / 2):
        box('Trough_End', (xx, (y0 + y1) / 2, z0 + t + (h - t) / 2), (t, y1 - y0 - 2 * t - .002, h - t), P['plank'], bevel=.005, seg=1, group='Wood', grain='y', uvw=1.2)
    for xx in (x0 + .2, x1 - .2):            # iron bands round the outside
        for (yy, w, d) in ((y0 - .003, x0, 0), (y1 + .003, x0, 0)):
            box('Trough_Band', (xx, yy, z0 + h * .55), (.04, .008, h * .9), P['forged_iron'], bevel=0., group='Main', grain='z', detail=1)
    box('Quench_Water', ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h - .09), (x1 - x0 - 2 * t - .004, y1 - y0 - 2 * t - .004, .02), P['water'], bevel=0., group='Main', uvw=.3)
    tongs(P, 'Trough_Tongs', (x0 + .25, y0 - .06, z0 + h + .006), a=math.radians(8), L=.6, lay=True)
    socket('Socket_Quench', ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h - .08))


def hammer(P, name, p, a, L=.38, head=(.13, .042, .042)):
    with xf(T(*p) @ RZ(a)):
        box(name + '_Head', (0., 0., head[2] / 2), head, P['forged_iron'], bevel=.004, seg=1, group='Main', grain='x', detail=1)
        along(name + '_Handle', (0., 0., head[2] / 2), (0., -L, .014), .013, P['timber'], verts=8, group='Wood', grain='y', detail=1)


def rack(P):
    x0, x1 = RACK_X; yb = PY - .12; zs = .85
    for xx in (x0, x1):
        box('Rack_Upright', (xx, yb, .95), (.08, .07, 1.9), P['timber'], bevel=.008, seg=1, group='Wood', grain='z')
    box('Rack_Shelf', ((x0 + x1) / 2, yb - .14, zs), (x1 - x0 + .08, .32, .035), P['plank'], bevel=.004, seg=1, group='Wood', grain='x', uvw=1.)
    for xx in (x0 + .4, x1 - .4):
        box('Rack_Bracket', (xx, yb - .1, zs - .1), (.04, .2, .16), P['timber'], bevel=.004, seg=1, group='Wood', grain='y')
    box('Rack_Rail', ((x0 + x1) / 2, yb - .045, 1.62), (x1 - x0 + .08, .05, .08), P['timber'], bevel=.006, seg=1, group='Wood', grain='x')
    for k in range(5):                         # tongs on iron hooks, jaws down
        xx = x0 + .25 + (x1 - x0 - .5) * k / 4
        torus('Rack_Hook', (xx, yb - .095, 1.6), .025, .005, P['forged_iron'], rot=(0, math.pi / 2, 0), major=12, minor=5)
        tongs(P, f'Rack_Tongs_{k}', (xx, yb - .095, 1.575 - (.52 + .03 * (k % 3))), a=0., L=.52 + .03 * (k % 3), open_=.03 + .015 * (k % 2))
    for k, (xx, L, hd) in enumerate(((x0 + .3, .36, (.12, .04, .04)), (x0 + .6, .42, (.15, .05, .05)), (x0 + .95, .34, (.1, .036, .036)))):
        hammer(P, f'Shelf_Hammer_{k}', (xx, yb - .05, zs + .018), math.radians(-8 + 6 * k), L, hd)
    # a set hammer and a swage block on the shelf's right end
    box('Shelf_Swage_Block', (x1 - .25, yb - .15, zs + .018 + .05), (.22, .18, .1), P['forged_iron'], bevel=.006, seg=1, group='Main', grain='x')
    socket('Socket_Tool_Rack', ((x0 + x1) / 2, yb - .3, FLOOR))


def charcoal_basket(P, R):
    c = (-2.0, -.05)
    bamboo_basket(P, 'Charcoal_Basket', (c[0], c[1], FLOOR), 1.1)
    for q in range(22):
        a = R.uniform(0, math.tau); r = R.uniform(0, .13); s = R.uniform(.025, .045)
        x, y = c[0] + r * math.cos(a), c[1] + r * math.sin(a); z = FLOOR + .2 + .045 * (1 - r / .13) - s * .3
        cyl('Basket_Charcoal', (x, y, z), s, s * 1.4, P['charcoal'], axis='x', verts=6, rot=(R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 3)), detail=1, group='Detail_Small')


def floor(P, R):
    box('Shed_Floor', (0., 0., (FLOOR + .006) / 2), (2 * PX + .3, 2 * PY + .3, FLOOR - .006), P['floor'], bevel=.01, seg=2, uvw=.35)     # its underside 6 mm up: the post pads' and poles' undersides are on the ground
    # a ring of scale and ash in front of the forge and under the anvil: darker flecks on the floor (small flat chips)
    for q in range(40):
        x = R.uniform(-1.9, 1.0); y = R.uniform(-.9, .4)
        if math.hypot(x - .2, y + .35) < .5: continue
        box('Floor_Scale', (x, y, FLOOR + .001), (R.uniform(.02, .05), R.uniform(.02, .05), .004), P['charcoal'], bevel=0., rot=(0, 0, R.uniform(0, 3)), detail=2, group='Detail_Small')


def growth(P, R):
    for _ in range(30):
        side = R.random()
        if side < .35: x, y = R.uniform(-2.3, 2.3), -PY - .22
        elif side < .6: x, y = R.uniform(-2.3, 2.3), PY + .22
        elif side < .8: x, y = -PX - .2, R.uniform(-1.7, 1.7)
        else: x, y = R.uniform(1.6, 2.25), R.choice((-1, 1)) * R.uniform(1.4, 1.75)      # right side: past the woodpile's ends, inside the 2.5 m half width
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 7), R.uniform(.12, .26), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


# ------------------------------------------------------------------ collision
def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            prism(sx * PX - .17, sx * PX + .17, sy * PY - .17, sy * PY + .17, 0., BEAM0)
    prism(FX0, FX1, FY0, FY1, 0., HEARTH)                               # hearth platform
    prism(CX0, CX1, CY0, CY1, ZH, ZC + .04)                            # chimney
    prism(HCX - HRX, HCX + HRX, HCY - HRY, HCY + HRY, HEARTH, ZH)       # the hood
    prism(-.83, -.45, .52, 1.46, 0., .62)                               # bellows box
    prism(-.27, .81, -.52, -.18, 0., 1.0)                               # anvil (heel to horn)
    prism(-.1, .5, -.65, -.05, 0., .52)                                 # its stump
    x0, x1, y0, y1 = TROUGH; prism(x0, x1, y0, y1, 0., .68)
    prism(RACK_X[0] - .05, RACK_X[1] + .05, PY - .32, PY - .08, 0., 1.9)
    prism(WOOD_X, WOOD_X + .45, -1.36, 1.36, 0., 1.15)
    prism(-2.17, -1.83, -.22, .12, 0., .6)                              # charcoal basket (0.6 m: higher than a step, so nobody stands on it)
    # roof above the beams, in steps under the curve (as VH04)
    zr = VR.under(0., 0.) - .06; zb = BEAM1
    ys = sorted([-1.85 + 3.7 * i / 200 for i in range(201)] + [0.])
    for k in range(4):
        za, zt = zb + (zr - zb) * k / 4, zb + (zr - zb) * (k + 1) / 4
        inside = [y for y in ys if VR.under(0., y) - .03 >= zt]
        if inside: prism(-2.35, 2.35, min(inside), max(inside), za, zt)
    return V, F


# ------------------------------------------------------------------ build
def build_fg01(P):
    R = random.Random('FG01')
    import cr_parts; cr_parts.ROUGH = dict(div=.08, r=.012, amp=.009, freq=4.5)     # rough field stone for every coarse Stone part (cr_parts.rbox)
    import vl_roof; vl_roof.MOSS3D = dict(p_pan=.75, p_roll=.55)                                       # cushions of real moss on the mossy tiles
    VR.configure(**ROOF)
    roof(P); frame(P, R)
    floor(P, R)
    n = forge(P, R); S['forge_stones'] = n
    rs02_parts(P)
    trough(P); rack(P); charcoal_basket(P, R)
    with xf(T(WOOD_X, 0., 0.) @ RZ(math.pi / 2)):                       # firewood along the right edge, ends to the outside
        for yl in (.1, .35):              # two poles under it (local y: in from the outer ends)
            along('Firewood_Sleeper', (-1.36, -yl, .031), (1.36, -yl, .031), .03, P['timber'], verts=8, group='Wood', grain='x')
        n0 = len(S['parts'])
        vw.stack('Firewood', -1.3, 1.3, 0., 0., .065, 1.08, P['firewood'], R, R=(.055, .07), L=.45, stagger=True, cut=.015, uvw=1.5)
    settle(S['parts'][n0:], S['parts'][n0 - 2:n0])
    growth(P, R)
    socket('Socket_ForgeLight', (PIT[0], PIT[1], HEARTH + .2))
    socket('Socket_Chimney_Smoke', (FCX, FCY, ZC + .05))
    socket('Socket_Anvil_Work', (.2, -1.1, FLOOR), rot=(0, 0, math.pi))
    socket('Socket_Forge_Front', (MX, FY0 - .6, FLOOR), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision()
    S['prop'] = dict(kind='vforge')
    __import__('vl_house').occluded_uvw()


NOTE = ('工坊爐棚（概念圖 1 右下）：5 × 4 m、高 3.5 m 的開敞木棚，六根柱子立在石柱礎上，前後簷檁、三道橫樑加短柱頂住脊檁和兩道檁條，'
        '屋頂下看得到椽子；瓦頂用 VL 筒瓦板瓦（和 VL01–05、VH01–04 同一套），為了 3.5 m 限高壓得比較平，煙囪穿出瓦面的地方開洞、補一圈灰泥，煙囪周圍是燻黑的新瓦；兩坡簷口一帶和山牆端長苔（概念圖 1 的爐棚屋頂苔多）。四面敞開。'
        '左後角一座圓頂石爐（照概念圖 1 右下）：橢圓形爐身（1.25 × 1.04 m）用灰褐毛石一圈一圈砌、灰泥芯，每塊石頭順著弧面、圓頂部分往'
        '內傾，上半收成圓頂，接一根圓石煙囪穿出屋頂（頂端燻黑，冒煙接口）；正面拱形爐口（楔形石拱圈順著爐身弧面、拱心石凸出），一塊長石當爐檻，爐口周'
        '圍與煙囪頂的石頭燻黑；爐膛裡燻黑、底下一層炭，部分炭在燒，炭上七道橘色火舌（炭和火焰的發光烘在 Main、Stone 圖集的 Emissio'
        'n，強度由遊戲設定）。炭堆做法照 RS02 鐵匠鋪改版；'
        '鐵砧（含木墩和錘子）、箱式風箱、火鉤直接用 RS02 的零件。周圍：木板淬火水槽（鐵箍、有水，槽邊擱一把火鉗）、工具架（掛五把火鉗、層板上三把錘和一塊型砧）、'
        '爐邊一籃木炭、右側簷下一排劈好的柴。碰撞：六根柱、爐身與煙囪、風箱、鐵砧與木墩、水槽、工具架、柴堆、炭籃、屋頂（沿弧度往上疊的方塊）；棚內可以走。')


def register(ASSETS):
    ASSETS['FG01_ForgeShed'] = dict(
        zh='工坊爐棚', kind='vforge', cond='diligent', palette=palette, build=build_fg01, limit=(5., 4., 3.5), tex=2048, tex_atlas={'Wood': 4096}, hidden_uvw_scale=.25, ver='v001',
        box=((-2.5, -2., 0.), (2.5, 2., 3.5)), ref='FG01/FG01-concept1', slot='A1_QingxiVillage_ForgeShed', minTier='standard', clamp_max=.03, uv_shape='CONVEX',
        atlases={'Main': ['Main', 'Detail_Small'], 'Stone': ['Stone'], 'Wood': ['Wood']},
        origin='centre of the footprint at ground level, front (the open working side) -Y',
        method='procedural mesh construction (art/source/village-houses-b/fg_forge.py; anvil, stump, bellows and fire hook from art/source/village-reskin-b/rs02_props.py; roof on vh_roof.py); '
               'procedural shaders baked to three atlases (Main 2048 with an Emission map for the burning coal and flames, Stone 2048, Wood 4096); roof tiles on the shared 1024 VL tile texture (VL_Shared)',
        reference='art/references/FG01/ (crop of A1_concept_1_overview lower right; proportions from the work pack written sizes, not measured from the image)',
        based_on='new piece (work pack 2026-11-28 FG01, concept A1_concept_1_overview lower right); round stone forge after concept 1, coal after RS02 (rs02_props.py), its anvil, stump, bellows and poker reused',
        note=NOTE)


# ------------------------------------------------------------------ measured checks
def vforge_checks(aid, check, cfg):
    from vl_checks import _bvh
    from ti_core import S as S_
    body = _bvh([o for g, o in S_['lods'][0].items() if not g.startswith('Detail_')])
    col = _bvh([S_['collision_obj']]) if S_.get('collision_obj') else None
    hitz = lambda x, y, z=6., f=body: (lambda h: round(h[0].z, 3) if h else None)(f((x, y, z), (0, 0, -1)))
    # open on all four sides: horizontal rays at 1.2 m from outside reach far inside (past the post lines)
    opens = {}
    for name, p, d, lim in (('front', (-.3, -4., 1.2), (0, 1, 0), -PY + .3), ('left', (-4., -.6, 1.2), (1, 0, 0), -PX + .3),
                            ('right', (4., -.6, 1.6), (-1, 0, 0), PX - .3)):
        h = body(p, d)
        opens[name] = round(h[0][1 if d[1] else 0], 3) if h else None
    ok_open = (opens['front'] is None or opens['front'] > -PY + .3) and (opens['left'] is None or opens['left'] > -PX + .3) and (opens['right'] is None or opens['right'] < PX - .3)
    check('open_shed_sides', ok_open, {'first_hit_m': opens})
    # forge mouth: from the front at the mouth's centre a ray meets the coal/back of the chamber well behind the face
    m = body((MX, -3., HEARTH + .12), (0, 1, 0))
    check('forge_mouth_open', m is not None and m[0].y > FY0 + .2, {'mouth_first_hit_y_m': round(m[0].y, 3) if m else None, 'forge_front_y_m': FY0})
    ch = hitz(FCX + .1, FCY - .1)
    rf = round(VR.under((CX0 + CX1) / 2, CY0 - .3) + RF.UNDER_T - RF.UNDER_TOP, 3)
    check('chimney_through_roof', ch is not None and ch > rf + .5 and ch <= 3.5, {'chimney_top_m': ch, 'roof_by_chimney_m': rf})
    a = hitz(0., -.35, 1.6)
    check('anvil_working_height', a is not None and .8 < a < 1.0, {'anvil_face_m': a})
    glow = [o.name for o in S_['parts'] if o.name.startswith(('Forge_Coal_Bed', 'Forge_Ember_Coal', 'Forge_Flame'))]
    check('forge_embers_present', len(glow) >= 5, {'glowing_parts': len(glow)})
    out = {'chimney_top_m': ch, 'anvil_face_m': a, 'forge_stones': S_.get('forge_stones')}
    if col:
        inside = col((-.3, -.6, 3.2), (0, 0, -1))
        check('collision_floor_open', inside is not None and inside[0].z > 2., {'first_hit_from_above_m': round(inside[0].z, 3) if inside else None})
    return out
