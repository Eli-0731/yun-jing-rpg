"""QP06a, the fence of the training ground (C, 12/04 pack, second batch): four posts, three bays of rails, a corner, the entrance.

Post_A   plain and sturdy; the rope crosses in front in an X
Post_B   short and thick, its top split by a wide drying crack; five turns side by side, a sixth has slipped
Post_C   thin and crooked, part of the top broken away; of the old grey rope two turns are left
Post_D   knotty, with the stub of a branch and some bark still on it; X
Rail_A   two old poles, one sagging, one bowed up
Rail_B   the upper pole sags and rests in the fork of a prop
Rail_C   the lower pole has broken and is mended with a splint and rope; moss on the upper one
Corner_A the thickest post, rails come in at right angles (+X and +Y)
Gate_A   two forked trunks and the pole that bars the way, lying open

How they fit: posts stand 2.5 m apart; the rails' axes are Z_UP and Z_LOW above the ground. Every rail ends as a pole HR thick, 1.22 m from the middle of
its bay, well inside the post; the post has a flat seat chopped into its side there, and its rope lies on the post only, above and below the rail. So a
rail may come in up to 6 degrees askew and the fence can follow a bend (the yard's is about 11 degrees from one post to the next).
"""
import random
import sys
from pathlib import Path
from math import pi, radians, sin, cos, atan2
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
for _p in ('qingxi-interiors-c', 'qingxi-bamboo-flowers-c'):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _p))
import qp_post as K   # noqa: E402
import qp_post_mats as MT

Z_UP, Z_LOW, HR, REACH, R_ = 0.72, 0.30, 0.044, 1.22, 0.0125
GROUPS = {'PostsAB': ('Post_A', 'Post_B'), 'PostsCD': ('Post_C', 'Post_D'), 'RailsAB': ('Rail_A', 'Rail_B'), 'RailCorner': ('Rail_C', 'Corner_A'), 'Gate': ('Gate_A',)}      # who shares an atlas
PIECES = tuple(n for g in GROUPS.values() for n in g)
REF = 'art/references/QP06a/'
E_, W_ = pi / 2, -pi / 2


def crack(a, z0, z1=None, w=0.0036, d=0.026, inn=0.45, fade=0.20):
    return dict(a=a, z0=z0, z1=z1, w=w, d=d, inn=inn, fade=fade)


def seats(p, *angles):
    return [dict(a=a, z=z, p=p, hz=0.050) for a in angles for z in (Z_UP, Z_LOW)]


HEMP = dict(base=(0.335, 0.230, 0.122), dirt=0.85)
X = lambda n, r=R_, **k: dict(z=Z_UP, r=r, hairs=90, turns=K.crossed(n, r, HR + 0.002), first=n, **k)
LOW = lambda up, low, r=R_, **k: dict(z=Z_LOW, r=r, turns=K.straight(up, low, r, HR + 0.002, gap=0.0), tail=0.045, hug=True, **k)

POSTS = {
    'Post_A': dict(
        zh='演武場圍籬木樁 A（粗直、交叉綁）', seed=5, H=1.00, R=0.108, taper=0.03, oval=0.030, oval_a=0.9, lean=(0.003, 0.0), bend=(0.004, 0.003), sawn=(0.05, -0.05), dome=0.011, flutes=0.0066, step=0.021,
        notches=seats(0.078, W_, E_), knots=[(0.42, 0.475, 0.020, 0.006), (2.3, 0.55, 0.022, 0.007)],
        cracks=[crack(-0.04, 0.10, None, 0.0046, 0.050, 0.14), crack(-0.62, 0.02, 0.98, 0.0026, 0.018), crack(0.55, 0.30, None, 0.0032, 0.028, 0.50), crack(1.02, 0.0, 0.62, 0.0026, 0.016), crack(-1.10, 0.44, None, 0.0030, 0.026, 0.42),
                crack(1.92, 0.12, None, 0.0036, 0.032, 0.40), crack(2.92, 0.05, None, 0.0040, 0.044, 0.20), crack(-2.10, 0.0, 0.80, 0.0028, 0.020), crack(-2.55, 0.40, None, 0.0030, 0.026, 0.55)],
        ropes=[X(2, rails=(W_, E_), tail=0.07), LOW(2, 1, rails=(W_, E_))],
        tufts=[(-0.9, 0.135, 10, 0.13, 0.020), (1.3, 0.14, 8, 0.10, 0.022), (2.7, 0.14, 12, 0.15, 0.024)],
        wood=dict(), rope=HEMP),
    'Post_B': dict(
        zh='演武場圍籬木樁 B（粗矮、樁頂裂開）', seed=13, H=0.955, R=0.122, taper=0.02, oval=0.025, oval_a=2.2, lean=(-0.006, 0.004), bend=(0.0, 0.003), sawn=(-0.03, -0.04), dome=0.020, flutes=0.0064, step=0.021,
        notches=seats(0.0852, W_, E_), knots=[(-2.2, 0.50, 0.026, 0.008)],
        cracks=[dict(crack(-0.02, 0.60, None, 0.0250, 0.094, 0.05, 0.40), dark=0.10), crack(-0.45, 0.02, None, 0.0032, 0.026, 0.52), crack(0.38, 0.0, 0.70, 0.0030, 0.022), crack(0.72, 0.36, None, 0.0036, 0.032, 0.35), crack(1.30, 0.40, None, 0.0030, 0.028, 0.50),
                crack(-1.05, 0.10, None, 0.0036, 0.034, 0.38), crack(3.05, 0.48, None, 0.0085, 0.062, 0.08, 0.36), crack(2.35, 0.0, 0.88, 0.0030, 0.022), crack(-1.95, 0.20, None, 0.0034, 0.030, 0.45), crack(-2.60, 0.0, 0.62, 0.0028, 0.018)],
        ropes=[dict(z=Z_UP, r=R_, turns=K.straight(3, 2, R_, HR + 0.002, loose=0.042, gap=0.0), first=5, hug=True, hairs=110, rails=(W_, E_), tail=0.05), LOW(1, 2, rails=(W_, E_))],
        tufts=[(-1.2, 0.15, 14, 0.16, 0.022), (0.6, 0.15, 7, 0.09, 0.026), (2.2, 0.155, 10, 0.12, 0.024)],
        split=[(-0.02, 0.0250, 1)],
        wood=dict(moss=1.0, climb=0.46, patches=((-0.11, 0.30, 0.045, 0.22),)), rope=dict(HEMP, base=(0.318, 0.220, 0.118))),
    'Post_C': dict(
        zh='演武場圍籬木樁 C（細彎、樁頂劈掉一塊）', seed=29, H=1.070, R=0.096, taper=0.07, oval=0.040, oval_a=0.4, lean=(0.006, 0.004), bend=(-0.014, 0.005), waves=[(2, 0.010, 0.004), (3, -0.005, 0.003)], sawn=(0.60, 0.10), torn=0.022, bristle=dict(n=170, ln=(0.002, 0.030), w=(0.008, 0.020)), dome=0.0, flutes=0.0058, step=0.020,
        notches=seats(0.068, W_, E_), knots=[(-0.55, 0.52, 0.018, 0.007), (1.95, 0.60, 0.020, 0.008)],
        cracks=[crack(0.12, 0.04, None, 0.0036, 0.034, 0.40), crack(-0.50, 0.0, 0.95, 0.0030, 0.022), crack(0.66, 0.30, None, 0.0034, 0.030, 0.35), crack(1.30, 0.0, 0.66, 0.0026, 0.018), crack(1.88, 0.40, None, 0.0032, 0.030, 0.45),
                crack(2.60, 0.05, None, 0.0036, 0.036, 0.30), crack(-3.05, 0.0, 0.85, 0.0032, 0.024), crack(-2.30, 0.10, 0.90, 0.0030, 0.022), crack(-1.15, 0.0, 0.70, 0.0026, 0.018)],
        ropes=[dict(z=Z_UP, r=0.0120, turns=[(HR + 0.0145, HR + 0.0165, 0.050, 0.058), (-HR - 0.014, -HR - 0.018, -0.066, -0.062)], rails=(W_, E_), tail=0.10, hairs=90)],
        tufts=[(-0.5, 0.12, 9, 0.12, 0.020), (1.7, 0.125, 14, 0.17, 0.022)],
        wood=dict(silver=0.62, moss=0.7, patches=((0.085, 0.42, 0.040, 0.30),), base=(0.176, 0.126, 0.084), raw=(0.300, 0.205, 0.128)), rope=dict(base=(0.212, 0.176, 0.128), dirt=1.25)),
    'Post_D': dict(
        zh='演武場圍籬木樁 D（多節、留樹皮、交叉綁）', seed=41, H=1.00, R=0.114, taper=0.05, oval=0.040, oval_a=1.6, twist=0.16, lean=(0.004, -0.004), bend=(0.006, 0.0), sawn=(-0.05, -0.06), dome=0.022, flutes=0.0054, bark_t=0.0075, step=0.021,
        notches=seats(0.082, W_, E_), knots=[(-0.30, 0.505, 0.050, 0.024), (0.42, 0.150, 0.028, 0.011), (2.45, 0.88, 0.024, 0.009), (-2.4, 0.24, 0.026, 0.010)],
        stubs=[(-0.30, 0.505, 0.027, 0.034)],
        bark=[dict(a=0.98, z=0.60, ha=0.52, hz=0.27), dict(a=1.25, z=0.93, ha=0.55, hz=0.12), dict(a=2.7, z=0.42, ha=0.85, hz=0.34)],
        cracks=[crack(0.12, 0.62, None, 0.0042, 0.040, 0.30), crack(-0.66, 0.0, None, 0.0032, 0.028, 0.48), crack(0.30, 0.0, 0.50, 0.0030, 0.020), crack(0.72, 0.0, 0.60, 0.0028, 0.018), crack(-1.25, 0.62, None, 0.0032, 0.030, 0.42), crack(1.22, 0.55, None, 0.0030, 0.026, 0.52),
                crack(2.02, 0.05, None, 0.0036, 0.036, 0.30), crack(3.0, 0.10, None, 0.0040, 0.042, 0.22), crack(-2.0, 0.0, 0.76, 0.0030, 0.020), crack(-2.7, 0.35, None, 0.0030, 0.028, 0.50)],
        ropes=[X(2, r=0.0127, rails=(W_, E_), tail=0.08), LOW(1, 2, rails=(W_, E_))],
        tufts=[(-1.0, 0.14, 12, 0.14, 0.022), (0.9, 0.145, 8, 0.11, 0.022), (-2.6, 0.145, 10, 0.13, 0.024)],
        wood=dict(moss=0.9, climb=0.36, silver=0.46, patches=((-0.10, 0.26, 0.040, 0.18),)), rope=HEMP),
    'Corner_A': dict(
        zh='演武場圍籬轉角樁', seed=59, H=1.10, R=0.133, taper=0.03, oval=0.022, oval_a=0.3, lean=(0.0, 0.003), bend=(0.004, -0.003), sawn=(0.03, -0.06), dome=0.024, flutes=0.0070, step=0.022,
        notches=seats(0.094, E_, pi), knots=[(-0.75, 0.46, 0.026, 0.008), (1.95, 0.88, 0.024, 0.008)],
        cracks=[crack(0.05, 0.16, None, 0.0050, 0.052, 0.16), crack(-0.40, 0.0, 0.92, 0.0030, 0.022), crack(0.52, 0.0, None, 0.0034, 0.030, 0.48), crack(0.98, 0.42, None, 0.0032, 0.028, 0.42), crack(-0.95, 0.22, None, 0.0040, 0.040, 0.28),
                crack(-1.62, 0.0, None, 0.0036, 0.034, 0.44), crack(-2.32, 0.06, 0.96, 0.0032, 0.024), crack(2.95, 0.40, None, 0.0040, 0.040, 0.30), crack(2.36, 0.0, None, 0.0036, 0.034, 0.40), crack(1.72, 0.0, 0.66, 0.0028, 0.020), crack(-2.80, 0.50, None, 0.0034, 0.030, 0.52)],
        ropes=[X(3, rails=(E_, pi), tail=0.07), LOW(2, 1, rails=(E_, pi))],
        tufts=[(-0.4, 0.165, 14, 0.15, 0.024), (-1.7, 0.165, 16, 0.18, 0.026), (2.35, 0.17, 12, 0.13, 0.024)],
        wood=dict(moss=1.0, climb=0.50, silver=0.50, patches=((-0.125, 0.50, 0.046, 0.62), (-0.06, 1.10, 0.075, 0.05))), rope=HEMP),
}
WOOD = dict(base=(0.176, 0.117, 0.071), silver=0.44, flake=1.10, climb=0.30, moss=0.85, wet=0.55, rings=0.8)

SKIRT = 0.055                                                                     # how far the earth's edge goes on below the ground
SEGS = 4                                                                          # the skin of a log is parted at that many cracks in the atlas, it packs closer so
DENSE = 1.35                                                                      # round the joint of a fork the grain runs every way: evenly dense there
FINE = 1.80                                                                       # how much denser the atlas is across the grain than its mean (and so much thinner along it)
RAIL = dict(H=2 * REACH, R=0.0455, taper=0.0, oval=0.025, swell=0.0, flutes=0.0028, am=0.62, step=0.036, butt=True, dome=0.001, sawn=(0.0, 0.0), cut=REACH)
RWOOD = dict(base=(0.190, 0.129, 0.079), silver=0.54, flake=0.55, under=(0.272, 0.180, 0.108), climb=0.08, moss=0.0, wet=0.35, rings=0.8, stains=0.24, kgrey=0.72)
RAILS = {                                                                         # (heights along the pole run from its left end; +x of the standing pole is down)
    'up_a': dict(RAIL, seed=71, bend=(0.040, 0.006), waves=[(2, 0.004, 0.006), (3, -0.005, 0.004), (5, 0.003, -0.003)], knots=[(0.10, 0.53, 0.034, 0.018), (-0.20, 1.86, 0.032, 0.017), (2.4, 1.2, 0.022, 0.008)],
                 cracks=[crack(-0.55, 0.05, 1.05, 0.0020, 0.013), crack(0.35, 0.70, 1.75, 0.0022, 0.014), crack(-1.35, 0.90, 2.30, 0.0024, 0.016), crack(3.0, 0.10, 2.2, 0.0018, 0.010), crack(1.6, 1.2, 2.2, 0.0016, 0.009)]),
    'low_a': dict(RAIL, seed=73, bend=(-0.036, -0.005), waves=[(2, -0.003, 0.005), (4, 0.004, 0.004)], knots=[(0.04, 1.50, 0.044, 0.016), (-0.7, 0.62, 0.020, 0.009)],
                  cracks=[crack(-0.40, 0.30, 1.30, 0.0022, 0.014), crack(0.55, 1.65, 2.35, 0.0020, 0.012), crack(-1.5, 0.1, 1.9, 0.0022, 0.014), crack(2.9, 0.3, 2.1, 0.0018, 0.010)]),
    'up_b': dict(RAIL, seed=79, bend=(0.058, 0.0), waves=[(2, -0.004, -0.006), (3, 0.004, 0.0), (5, -0.003, 0.003)], knots=[(0.05, 0.55, 0.030, 0.014), (-0.15, 1.62, 0.030, 0.014), (-1.2, 2.10, 0.022, 0.009)],
                 cracks=[crack(-0.30, 0.62, 1.60, 0.0024, 0.016), crack(-1.45, 0.20, 1.50, 0.0024, 0.016), crack(0.50, 1.40, 2.30, 0.0020, 0.012), crack(3.0, 0.40, 2.0, 0.0018, 0.010)]),
    'low_b': dict(RAIL, seed=83, bend=(0.016, 0.004), waves=[(3, 0.007, 0.004), (4, -0.005, 0.0)], knots=[(0.3, 0.70, 0.020, 0.008)],
                  cracks=[crack(-0.6, 0.20, 1.40, 0.0020, 0.013), crack(0.25, 1.20, 2.25, 0.0022, 0.013), crack(-1.6, 0.6, 2.2, 0.0022, 0.014), crack(2.8, 0.2, 1.8, 0.0018, 0.010)]),
    'up_c': dict(RAIL, seed=89, bend=(-0.026, 0.006), waves=[(2, 0.005, -0.004), (3, 0.004, 0.003)], knots=[(-0.1, 1.05, 0.022, 0.009), (0.5, 2.05, 0.020, 0.008)],
                 cracks=[crack(-0.45, 0.10, 1.10, 0.0022, 0.014), crack(0.4, 0.95, 2.2, 0.0020, 0.013), crack(-1.4, 0.30, 1.9, 0.0026, 0.017), crack(3.0, 0.2, 2.2, 0.0018, 0.010)]),
    'low_c': dict(RAIL, seed=97, bend=(0.022, -0.003), waves=[(3, -0.006, 0.0), (5, 0.004, 0.003)], knots=[(0.2, 2.00, 0.020, 0.008)],
                  hollows=[dict(a=-0.05, z=0.83, ha=1.35, hz=0.19, d=0.030, fray=16)],
                  cracks=[crack(-0.35, 0.36, 1.10, 0.0042, 0.024, fade=0.26), crack(0.32, 0.58, 1.24, 0.0046, 0.026, fade=0.18), crack(-1.10, 0.55, 1.20, 0.0036, 0.020), crack(1.05, 1.35, 2.30, 0.0020, 0.012), crack(3.0, 0.2, 2.2, 0.0018, 0.010)]),
}


def whittle(o, ln, r):
    """The splint's near end is cut away to a thin tongue against the rail (its back, +y), ragged where the knife ran out."""
    for v in o.data.vertices:
        if v.co.z < ln:
            t = 1 - v.co.z / ln
            a = atan2(v.co.y, v.co.x)
            back = r * 0.90
            v.co.y = back + (v.co.y - back) * (1 - 0.84 * t ** 0.8)
            v.co.x *= 1 - 0.30 * t ** 2
            v.co.z += t ** 3 * (0.010 * sin(a * 3 + 1.0) + 0.007 * sin(a * 7 + 0.4) + 0.012 * sin(v.co.x * 260))
    o.data.update()


def broken(name, mat, L, h, seed):
    """Where a rail has broken: long splinters still fast at one end, lifted out of the break, from both sides of it."""
    rng = random.Random(seed)
    b = K.Buf()
    for k in range(34):
        up = 1 if k % 3 else -1                                                  # most come from the left part
        a = h['a'] + rng.uniform(-0.95, 0.95) * h['ha']
        z = h['z'] - up * h['hz'] * rng.uniform(0.62, 1.02)
        ln = rng.uniform(0.070, 0.230) * (1.0 if up > 0 else 0.70)
        w = rng.uniform(0.006, 0.0170)
        lift, side = rng.uniform(-0.004, 0.030) * (ln / 0.15), rng.gauss(0, 0.07)
        m = 6
        pts, nr = [], []
        r0 = L.skin(a, z - up * 0.02)[0] - 0.003 - 0.010 * rng.random() ** 1.6
        for i in range(m):
            t = i / (m - 1)
            aa, zz = a + side * t ** 1.4 * ln / L.R, z + up * ln * t
            d, (x, y) = L.dir(aa), L.axis(zz)
            r = r0 + lift * t ** 1.7
            pts.append(Vector((x + r * d[0], y + r * d[1], zz))); nr.append(Vector((d[0], d[1], 0)))
        gid = K.Buf.new_grid(kind='sliver', cols=3, total=m, rows=((0, 2, m - 1), (0, m - 1)), keep=((0, 1, 2), (0, 1, 2)), drop=(rng.random() < 0.3, rng.random() < 0.7))
        K.sliver(b, pts, nr, w, rng.uniform(0.0025, 0.0050), gid, 0.35 + 0.4 * rng.random(), rng.uniform(0, 1.6), tip=0.10, pw=rng.uniform(1.2, 2.2), hol=3.0, cleft=rng.uniform(0.0, 1.0) ** 0.7)
    return b.obj(name, mat, 24)


def foot(name, L, seed, r, h):
    """The yard's earth trodden in round a post: a low heap that runs out into the ground, crumbs on its edge."""
    s = dict(seed=seed, earth=dict(r=r, h=h, skirt=SKIRT), stones=[])
    m = MT.soil(f'{name}_soil', moss=0.35)
    return [K.earth('Earth', m, L, s), K.clods('Clods', m, L, s)]


def tone(k, w):
    return {q: tuple(x * k for x in v) if q in ('base', 'raw', 'polish') else v for q, v in w.items()}


def pole(name, tag, s, wood, base=30, extra=()):
    """One log with its material: (objects, Log)"""
    s = dict(dict(fine=FINE, room=0.0014, segs=SEGS), **s)                                   # (a crack's walls are black: they need next to no room in the atlas)
    a0 = max((c['a'] for c in s['cracks']), key=lambda a: abs(K.wrap(a)))           # where the skin's seam lies (K.trunk)
    tw, R = s.get('twist', 0.0), s['R']
    kn = [(z + s['seed'] * 0.37, (a0 + (a - a0) % (2 * pi) - tw * z) * R, size) for a, z, size, _ in s.get('knots', ())]
    mat = MT.log(f'{name}_{tag}', knots=kn, turn=s['seed'] * 1.9, **wood)
    o, L = K.trunk(tag, mat, s, base)
    out = [o]
    if any(h.get('fray') for h in s.get('hollows', ())):
        out.append(K.splinters(f'{tag}Fray', MT.fray(f'{name}_{tag}_fray', wood.get('raw', (0.345, 0.222, 0.128))), L, s))
    out += [K.shards(f'{tag}Shards', mat, L, s), K.bristle(f'{tag}Bristle', mat, L, s)]
    return [q for q in out if q], L


def move(objs, M):
    for o in objs:
        o.data.transform(M)
    return objs


def stub(name, L, at, wood, k):
    """What is left of a sawn-off branch: a short thick peg that comes out of the knot, a little upwards."""
    a, z, r, ln = at
    s = dict(seed=101 + k, H=ln + 0.05, R=r, taper=-0.10, oval=0.05, swell=0.0, am=0.45, flutes=0.0022, step=0.014, dome=0.004, sawn=(0.25, 0.1), cracks=[crack(3.0, 0.02, None, 0.0014, 0.007, 0.5, 0.03), crack(0.2, 0.02, None, 0.0014, 0.007, 0.4, 0.03), crack(-1.6, 0.02, None, 0.0012, 0.006, 0.6, 0.03)])
    objs, _ = pole(name, f'Stub{k}', s, dict(wood, moss=0.0, climb=0.05), 14)
    x, y = L.axis(z)
    d, rr = L.dir(a), L.skin(a, z)[0]
    M = Matrix.Translation((x + d[0] * (rr - 0.052), y + d[1] * (rr - 0.052), z - 0.012)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(radians(68), 4, 'X')
    return move(objs, M)


def inside(name, mat, L, w, seed):
    """Fibres that still stand in a wide drying crack: torn off one wall, they lean across the gap."""
    a0, half, _ = w
    rng = random.Random(seed)
    b = K.Buf()
    for k in range(15):
        sg = 1 if k % 2 else -1
        z1 = L.H - 0.012 - 0.16 * rng.random() ** 1.3
        ln = rng.uniform(0.07, 0.17)
        dep = rng.uniform(0.004, 0.050)
        wide = half * 1.75 * max(0.12, 1 - (L.H - z1) / 0.36)                       # half the gap where the splinter ends
        pts, nr = [], []
        for i in range(5):
            t = i / 4
            z = z1 - ln * (1 - t)
            r = L.skin(a0, z)[0] - dep
            x, y = L.axis(z)
            d, sd = L.dir(a0), (cos(a0), sin(a0))
            off = sg * wide * (1.0 - rng.uniform(0.3, 0.9) * t ** 1.6)
            pts.append(Vector((x + r * d[0] + off * sd[0], y + r * d[1] + off * sd[1], z))); nr.append(Vector((d[0], d[1], 0)))
        gid = K.Buf.new_grid(kind='sliver', cols=3, total=5, rows=((0, 2, 4), None), keep=((0, 1, 2), None), drop=(rng.random() < 0.4, True))
        K.sliver(b, pts, nr, rng.uniform(0.005, 0.012), rng.uniform(0.002, 0.004), gid, 0.3 + 0.5 * rng.random(), rng.uniform(0, 1.6), tip=0.10, pw=rng.uniform(1.2, 2.0), hol=3.0, cleft=rng.uniform(0.3, 1.0))
    return b.obj(name, mat, 24)


def post(n):
    s = POSTS[n]
    a = f'QP06a_{n}'
    wood = dict(WOOD, **s['wood'])
    objs, L = pole(a, 'Trunk', s, wood, 52)
    for k, at in enumerate(s.get('stubs', ())):
        objs += stub(a, L, at, wood, k)
    for i, q in enumerate(s['ropes']):
        objs.append(K.lash(f'Rope{i}', MT.rope(f'{a}_rope{i}', r=q['r'], **s['rope']), L, q, s['seed'] * 3 + i))
    for k, w in enumerate(s.get('split', ())):
        objs.append(inside(f'Fibres{k}', objs[0].data.materials[0], L, w, s['seed'] + 60))
    K.weed(objs)
    grass = [K.grass('Blades', MT.blade(f'{a}_blade'), L, s['tufts'], s['seed'] + 5)]
    corner = n.startswith('Corner')
    return dict(asset=a, zh=s['zh'], main=objs, grass=grass, earth=foot(a, L, s['seed'], s['R'] * 1.75, 0.030), solid=[('post', L)], ref=REF + 'posts-cand-4.png',
                origin='foot of the post, z = 0 on the ground; rails come in along ' + ('+X and +Y' if corner else '-X and +X') + ', the front is -Y',
                note='Rails end in the two seats on each side, axes 0.72 and 0.30 m up, at most 6 degrees askew. Detail_Grass may be hidden on low settings. Detail_Earth goes on %.1f cm below z = 0, so it also closes with grass, slabs or a slope; hide it on a clean floor.' % (100 * SKIRT),
                info=dict(post_height_m=s['H'], post_diameter_m=round(2 * s['R'], 3), rail_axis_heights_m=[Z_UP, Z_LOW], grid_m=2.5))


def rail(n):
    a = f'QP06a_{n}'
    k = n[-1].lower()
    objs, logs, soil = [], {}, []
    for tag, z, key in (('Upper', Z_UP, f'up_{k}'), ('Lower', Z_LOW, f'low_{k}')):
        s = RAILS[key]
        wood = tone({'up_b': 0.94, 'low_a': 1.05, 'low_c': 0.97}.get(key, 1.0), RWOOD)
        if key == 'up_c':
            wood['perch'] = ((0.36, 0.24, 0.32), (0.70, 0.13, 0.16), (-0.62, 0.15, 0.10))
        if key == 'low_c':
            wood.update(polish=(0.205, 0.143, 0.092), raw=(0.262, 0.186, 0.120))
        o, L = pole(a, tag, s, wood)
        if key == 'low_c':
            o.append(broken('Splinters', o[0].data.materials[0], L, s['hollows'][0], 977))
        if key == 'low_c':                                                       # the mend: a splint in front of the break, bound with eight turns
            sp = dict(RAIL, seed=103, H=0.50, R=0.0270, taper=0.06, bend=(0.003, 0.0), step=0.024, cracks=[crack(3.0, 0.05, 0.45, 0.0014, 0.008), crack(0.3, 0.10, 0.44, 0.0018, 0.010), crack(-0.9, 0.05, 0.36, 0.0016, 0.009)])
            o2, L2 = pole(a, 'Splint', sp, tone(0.92, RWOOD), 22)
            whittle(o2[0], 0.120, 0.0270)
            at = (-0.004, -(0.0455 + 0.0270) + 0.004, 0.965)
            o += move(o2, Matrix.Translation(at))
            o.append(K.band('Rope0', MT.rope(f'{a}_rope0', r=0.0115, **HEMP), K.Pair(L, L2, at), dict(z=1.215, turns=8, r=0.0115, a=2.5, ends=(0.02, 0.05)), 311))
        objs += K.lay(o, -REACH, z)
        logs[tag] = L
    solid = [('box', (-1.16, -0.05, z - 0.055), (1.16, 0.05, z + 0.055)) for z in (Z_UP, Z_LOW)]
    if k == 'b':                                                                  # a forked branch set under the sagging rail, its foot behind the fence
        yf, crotch = 0.158, 0.590
        lean = (-0.10, -yf / crotch)
        f = radians(26)                                                          # its arms stand before and behind the rail
        d = (sin(f), cos(f))
        base = dict(RAIL, R=0.0255, am=0.35, flutes=0.0016, step=0.026)
        w = tone(0.86, RWOOD)
        for tag, sg, H, zb, seed in (('Prop', -1, 0.775, 0.0, 107), ('PropArm', 1, 0.735, 0.43, 109)):         # (the second arm starts inside the stem)
            s = dict(base, seed=seed, H=H - zb, lean=lean, thin=[(0.50 - zb, 0.60 - zb, 0.80)] if sg < 0 else [], sawn=(sg * -0.3 * d[0], sg * -0.3 * d[1]), dome=0.002,
                     veer=[(0.535 - zb, 0.05, sg * 0.78 * d[0] - lean[0], sg * 0.78 * d[1] - lean[1]), (0.672 - zb, 0.03, -sg * 0.45 * d[0], -sg * 0.45 * d[1])],
                     knots=[(0.2, 0.22, 0.014, 0.006), (-0.6, 0.44, 0.013, 0.005)] if sg < 0 else [], cracks=[crack(3.0, 0.05, 0.5 if sg < 0 else 0.25, 0.0012, 0.007), crack(0.1, 0.10, 0.52 if sg < 0 else 0.26, 0.0014, 0.008), crack(-1.2, 0.08, 0.55 if sg < 0 else 0.24, 0.0012, 0.006)])
            if sg > 0:
                s['R'] *= 0.80
            o, L = pole(a, tag, s, dict(w, moss=0.4, climb=0.10), 16)
            if sg < 0:
                soil = move(foot(a, L, seed, 0.085, 0.018), Matrix.Translation((0.065, yf, 0)))
            objs += move(o, Matrix.Translation((0.065 + lean[0] * zb, yf + lean[1] * zb, zb)))
        solid.append(('bar', (0.065, yf, 0.0), (0.0, 0.0, 0.62), 0.03))
    K.weed(objs)
    return dict(asset=a, zh={'a': '演武場圍籬橫木段 A（兩根舊圓木）', 'b': '演武場圍籬橫木段 B（樹杈撐木）', 'c': '演武場圍籬橫木段 C（斷過、夾木綁補）'}[k], main=objs, grass=[], earth=soil, solid=solid, ref=REF + 'rails-cand-2.png',
                origin='middle of the bay, z = 0 on the ground; the posts stand at x = -1.25 and +1.25',
                note='One bay, 2.5 m from post to post; its ends run 3 cm short of the posts\' middle and are hidden in them. May be turned by 180 degrees.',
                info=dict(rail_axis_heights_m=[Z_UP, Z_LOW], grid_m=2.5, rail_end_x_m=REACH))


GATE = {                                                                          # the longer arm leans out and back, the shorter one in and to the front
    'L': dict(H=1.365, H2=1.270, seed=113, side=-1, knots=[(1.2, 0.52, 0.026, 0.009), (-0.5, 1.16, 0.018, 0.005)],
              cracks=[crack(0.06, 0.08, None, 0.0044, 0.044, 0.30), crack(-0.52, 0.0, 0.92, 0.0030, 0.022), crack(0.60, 0.0, 0.80, 0.0030, 0.022), crack(1.25, 0.16, 1.10, 0.0034, 0.028), crack(1.95, 0.0, 0.70, 0.0030, 0.020),
                      crack(3.0, 0.12, None, 0.0040, 0.036, 0.30), crack(-1.15, 0.30, None, 0.0034, 0.028, 0.45), crack(-1.95, 0.0, None, 0.0034, 0.030, 0.42), crack(-2.55, 0.30, 1.05, 0.0030, 0.022)]),
    'R': dict(H=1.375, H2=1.245, seed=127, side=1, knots=[(0.22, 0.455, 0.024, 0.008), (-0.95, 0.62, 0.028, 0.010)],
              cracks=[crack(-0.10, 0.06, None, 0.0048, 0.046, 0.30), crack(0.48, 0.0, 0.62, 0.0030, 0.022), crack(-0.66, 0.0, 0.88, 0.0032, 0.022), crack(0.95, 0.35, None, 0.0032, 0.028, 0.45), crack(-1.45, 0.10, 1.05, 0.0032, 0.026),
                      crack(1.85, 0.0, None, 0.0036, 0.030, 0.40), crack(2.95, 0.15, 1.10, 0.0036, 0.030), crack(-2.25, 0.0, None, 0.0034, 0.028, 0.48), crack(2.35, 0.0, 0.66, 0.0028, 0.020)]),
}


def seam(parts, z0=0.83, z1=1.16):
    """Wood grows on over the joint of a fork, so there its grain runs along the joint, whichever limb it belongs to. The points of both limbs get:
    seam  1 at the joint, 0 from 6 cm on; sv  how far across the joint they lie (< 0 on the first limb, > 0 on the second; the grain is drawn on
    (height, sv) there); pit  1 in the corner between the limbs, where dirt gathers. parts as for graft(), before the limbs are moved."""
    st, tab = 0.008, []
    for i, (_, L, at) in enumerate(parts):
        _, M, bt = parts[1 - i]
        t = []
        for j in range(int((z1 - z0) / st) + 1):
            z = z0 + j * st
            (x, y), (u, v) = L.axis(z - at[2]), M.axis(z - bt[2])
            x, y, u, v = x + at[0], y + at[1], u + bt[0], v + bt[1]
            c = atan2(u - x, -(v - y))                                              # towards the other limb
            side = []
            for sg in (-1, 1):
                a = 0.0
                while a < pi:                                                    # outwards from there, until the skin comes out of the other limb
                    r, d = L.skin(K.wrap(c + sg * a), z - at[2])[0], L.dir(c + sg * a)
                    p, q = x + r * d[0] - u, y + r * d[1] - v
                    if (p * p + q * q) ** 0.5 > M.skin(K.wrap(atan2(p, -q)), z - bt[2])[0]:
                        break
                    a += 0.02
                side.append(a)
            t.append((c, *side))
        tab.append(t)
    top = z0 + st * (1 + max(j for j, q in enumerate(tab[0]) if max(q[1:]) > 0.03))
    _, L, at = parts[0]
    (x, y), (u, v) = L.axis(top - at[2]), parts[1][1].axis(top - parts[1][2][2])
    pit = Vector(((x + at[0] + u + parts[1][2][0]) / 2, (y + at[1] + v + parts[1][2][1]) / 2, top + 0.012))
    for i, (objs, L, at) in enumerate(parts):
        for o in objs:
            out = {q: [] for q in ('seam', 'sv', 'pit')}
            for w in o.data.vertices:
                p = w.co
                f = min(max((p.z - z0) / st, 0.0), len(tab[i]) - 1.001)
                (c, a0, a1), n, f = tab[i][int(f)], tab[i][int(f) + 1], f % 1
                x, y = L.axis(p.z - at[2])
                x, y = p.x - at[0] - x, p.y - at[1] - y
                a = K.wrap(atan2(x, -y) - c)
                s = (abs(a) - K.lerp(a0 if a < 0 else a1, n[1] if a < 0 else n[2], f)) * (x * x + y * y) ** 0.5
                out['sv'].append(s if i else -s)
                out['seam'].append((1 - K.smooth(s, 0.008, 0.060)) * K.smooth(p.z, z0, z0 + 0.03) * (1 - K.smooth(p.z, top + 0.01, top + 0.06)))
                out['pit'].append(min(1.0, 1.25 * 2.718 ** -((p - pit).length / 0.042) ** 2))
            for q, x in out.items():
                o.data.attributes.new(q, 'FLOAT', 'POINT').data.foreach_set('value', x)
    print(f'seam: the limbs part at z = {top:.3f}')


def graft(parts, k=0.055, z0=0.905, z1=0.955):
    """Two limbs that stand in one another grow together: where their skins meet the angle between them is filled, k wide (a smooth union). Both are
    moved alike up to the middle, so the line where they meet stays closed. parts: [(objects, Log, where its foot stands)], in the same space; nothing moves below z0."""
    def dist(i, p):
        _, L, at = parts[i]
        z = p.z - at[2]
        if not 0.0 <= z <= L.H:
            return 1.0
        x, y = L.axis(z)
        x, y = p.x - at[0] - x, p.y - at[1] - y
        return (x * x + y * y) ** 0.5 - L.skin(K.wrap(atan2(x, -y)), z)[0]

    def grad(i, p, e=0.004):
        return Vector([(dist(i, p + d) - dist(i, p - d)) / (2 * e) for d in (Vector((e, 0, 0)), Vector((0, e, 0)), Vector((0, 0, e)))])
    todo = []
    for i, (objs, L, _) in enumerate(parts):
        for o in objs:
            for v in o.data.vertices:
                p = v.co.copy()
                if p.z < z0:
                    continue
                w = k * K.smooth(p.z, z0, z1)
                gi = grad(i, p)
                own = dist(i, p)                                                   # (cracks lie below the skin and stay as deep as they are)
                q = p - gi * (own / max(gi.length_squared, 0.3)) if own < 0.9 else p
                if w < 1e-4 or abs(dist(1 - i, q)) > 1.6 * w or own > 0.9:
                    continue
                s = q.copy()
                for _ in range(6):                                                 # out to where the filled surface is
                    ga, gb = grad(i, s), grad(1 - i, s)
                    a, b = dist(i, s) / max(ga.length, 0.5), dist(1 - i, s) / max(gb.length, 0.5)
                    h = max(0.0, 1 - abs(a - b) / w)
                    f = min(a, b) - h * h * w / 4 if b > -0.4 * w else a - max(0.0, 1 + b / w) ** 2 * w / 4
                    f += min(0.011, 0.55 * max(0.0, a - b))                         # past the middle it dives under the other one: a clean line, no shreds
                    t = K.smooth(b, 1.4 * w, 0.0) * 0.98
                    n = (ga.normalized() + gb.normalized() * t)
                    n = n.normalized() if n.length > 0.2 else ga.normalized()
                    s -= n * max(-0.012, min(0.012, f / max(0.35, n.dot(ga.normalized()))))
                todo.append((v, s - q))
    for v, d in todo:
        v.co += d
    print(f'graft: {len(todo)} points, up to {max(d.length for _, d in todo) * 1000:.0f} mm')
    for objs, _, _ in parts:
        for o in objs:
            pit, near = [x.value for x in o.data.attributes['pit'].data], {}      # in the corner itself neither limb knows which way is out: smooth it
            for e in o.data.edges:
                a, b = e.vertices
                near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
            hot = [i for i, x in enumerate(pit) if x > 0.12]
            for _ in range(6):
                new = {i: sum((o.data.vertices[j].co for j in near[i]), Vector()) / len(near[i]) for i in hot}
                for i, q in new.items():
                    v = o.data.vertices[i]
                    v.co = v.co.lerp(q, 0.55 * min(1.0, 1.6 * pit[i]))
            o.data.update()


SPLAY = 0.74                                                                      # how much an arm leans: sideways per height


def settle(pole_o, solids, M_of, lo=1.05, hi=1.40):
    """The lowest height at which the pole lies in the fork (it beds in by 2 mm)."""
    tree = BVHTree.FromPolygons([v.co.copy() for o in solids for v in o.data.vertices], [tuple(i + k for i in p.vertices) for k, o in zip(offsets(solids), solids) for p in o.data.polygons], epsilon=0.0)
    P = [v.co.copy() for v in pole_o.data.vertices]
    F = [tuple(p.vertices) for p in pole_o.data.polygons]
    hit = lambda z: bool(BVHTree.FromPolygons([M_of(z) @ v for v in P], F, epsilon=0.0).overlap(tree))
    z = hi
    while not hit(z):
        z -= 0.012
        if z < lo:
            raise ValueError('the pole falls through')
    for st in (0.006, 0.003, 0.0015):
        if not hit(z + st):
            continue
        z += st
    return z - 0.001


def offsets(objs):
    out, k = [], 0
    for o in objs:
        out.append(k); k += len(o.data.vertices)
    return out


def gate(n):
    a = f'QP06a_{n}'
    objs, forks, solid, tufts, soil = [], {}, [], [], []
    wood = dict(WOOD, moss=0.95, climb=0.34, silver=0.50, fork=True)
    for k, g in GATE.items():
        sd, x0 = g['side'], 1.25 * g['side']
        d = (sd * sin(pi / 4), cos(pi / 4))                                      # (45 degrees: the pole fits between the arms lying open, straight back, as well as closed)
        out_ = E_ if sd > 0 else W_
        base = dict(R=0.116, taper=0.02, oval=0.025, flutes=0.0060, step=0.024)
        s = dict(base, seed=g['seed'], H=g['H'], zones=[(0.86,), (1.035, DENSE, DENSE)], lean=(0.0, 0.0), bend=(0.003 * sd, 0.004), thin=[(0.90, 1.12, 0.65)], dome=0.010, sawn=(-0.32 * d[0], -0.32 * d[1]),
                 veer=[(0.875, 0.09, SPLAY * d[0], SPLAY * d[1]), (1.215, 0.05, -0.36 * d[0], -0.36 * d[1])], notches=seats(0.084, out_), knots=g['knots'], cracks=g['cracks'])
        o, L = pole(a, f'Trunk{k}', s, wood, 52)
        zb = 0.80
        s2 = dict(base, seed=g['seed'] + 4, H=g['H2'] - zb, zones=[(1.05 - zb, DENSE, DENSE)], R=0.0800, thin=[(0.02, 0.26, 0.79)], swell=0.0, am=0.7, taper=0.10, flutes=0.0036, dome=0.008, sawn=(0.32 * d[0], 0.32 * d[1]), lean=(-0.38 * d[0], -0.38 * d[1]), veer=[(0.885 - zb, 0.09, -(SPLAY - 0.38) * d[0], -(SPLAY - 0.38) * d[1]), (1.190 - zb, 0.05, 0.34 * d[0], 0.34 * d[1])],
                  cracks=[crack(0.15, 0.10, None, 0.0030, 0.020, 0.35, 0.12), crack(-0.9, 0.12, None, 0.0024, 0.016, 0.50, 0.12), crack(1.3, 0.10, None, 0.0024, 0.016, 0.45, 0.12), crack(2.9, 0.10, None, 0.0030, 0.020, 0.40, 0.12), crack(-2.1, 0.14, None, 0.0022, 0.014, 0.55, 0.12)])
        o2, L2 = pole(a, f'Arm{k}', s2, dict(wood, moss=0.0), 30)
        at = (*L.axis(zb), zb)
        move(o2, Matrix.Translation(at))
        seam([(o, L, (0, 0, 0)), (o2, L2, at)])
        graft([(o, L, (0, 0, 0)), (o2, L2, at)])
        o += o2
        A = HR + R_ + 0.003                                                      # one rail to hold, on the outside: there the rope passes above and below it, on the inside it lies side by side
        hold = [(A, R_ * 1.05, None, None), (-A, -R_ * 1.05, None, None)] if sd < 0 else [(R_ * 1.05, A, None, None), (-R_ * 1.05, -A, None, None)]
        o.append(K.band(f'Rope{k}0', MT.rope(f'{a}_rope{k}0', r=0.0140, **HEMP), L, dict(z=0.848, turns=3, r=0.0140, a=2.2 * sd, ends=(0.03, 0.05)), g['seed'] * 3))
        o.append(K.lash(f'Rope{k}1', MT.rope(f'{a}_rope{k}1', r=R_, **HEMP), L, dict(z=Z_UP, r=R_, turns=hold, rails=(W_, E_), tail=0.05), g['seed'] * 3 + 1))
        r2 = R_ if sd < 0 else 0.0127
        o.append(K.lash(f'Rope{k}2', MT.rope(f'{a}_rope{k}2', r=r2, **HEMP), L, dict(z=Z_LOW, r=r2, turns=hold, rails=(W_, E_), tail=0.04), g['seed'] * 3 + 2))
        gr = K.grass('Blades', MT.blade(f'{a}_blade'), L, [(-1.3 * sd, 0.145, 12, 0.15, 0.022), (0.5 * sd, 0.15, 8, 0.10, 0.024), (2.6, 0.15, 14, 0.17, 0.024)], g['seed'] + 5)
        ea = foot(f'{a}_{k}', L, g['seed'], 0.205, 0.030)
        move(o + [gr] + ea, Matrix.Translation((x0, 0, 0)))
        objs += o; tufts.append(gr); soil += ea
        forks[k] = [q for q in o if q.name.split('.')[0] in (f'Trunk{k}', f'Arm{k}')]
        solid.append(('post', L, x0))
    K.weed(objs)
    ln, over = 2.88, 0.19                                                         # the pole, and how far it sticks out beyond its fork
    s = dict(RAIL, seed=131, H=ln, cut=ln / 2, R=0.0410, taper=0.10, bend=(0.012, 0.010), waves=[(2, 0.012, 0.010), (3, -0.008, 0.007), (5, 0.005, 0.0)], knots=[(-0.2, 0.95, 0.024, 0.011), (0.3, 1.90, 0.022, 0.010), (-1.5, 1.45, 0.020, 0.009), (2.2, 2.35, 0.020, 0.008)], step=0.034,
             cracks=[crack(-0.5, 0.2, 1.3, 0.0022, 0.014), crack(0.4, 1.1, 2.6, 0.0022, 0.014), crack(-1.5, 0.4, 2.2, 0.0024, 0.015), crack(3.0, 0.2, 2.6, 0.0018, 0.010), crack(1.6, 0.6, 2.0, 0.0018, 0.010)])
    bar, _ = pole(a, 'Pole', s, dict(tone(1.02, RWOOD), wet=0.20))
    K.lay(bar, -over, 0.0)
    # closed: level across both forks; open: out of the right one, its far end on the ground behind the left one
    zc = settle(bar[0], forks['L'] + forks['R'], lambda z: Matrix.Translation((-1.25, 0, z)))
    tilt, z = radians(24), 1.15
    turn = lambda t: Matrix.Rotation(radians(94), 4, 'Z') @ Matrix.Rotation(t, 4, 'Y')
    P = [v.co.copy() for v in bar[0].data.vertices]
    x = -1.25
    for k in range(5):
        if k < 2:                                                                # it slides to where it lies lowest between the arms
            x = min((-1.25 + 0.012 * i for i in range(-5, 6)), key=lambda q: settle(bar[0], forks['L'], lambda h: Matrix.Translation((q, 0, h)) @ turn(tilt)))
        z = settle(bar[0], forks['L'], lambda h: Matrix.Translation((x, 0, h)) @ turn(tilt))
        for _ in range(12):
            tilt += (min((turn(tilt) @ p).z for p in P) + z) / (ln - over)
    low = min((turn(tilt) @ p).z for p in P) + z
    pose = Matrix.Translation((x, 0, z - low)) @ turn(tilt)
    print(f'pole: closed at z = {zc:.3f}; open at x = {x:.3f}, z = {z - low:.3f}, turned 94 degrees, falling {tilt * 180 / pi:.2f} degrees')
    for o in bar:
        o.matrix_world = pose
    far = pose @ Vector((ln - over, 0, 0))
    solid.append(('bar', tuple(pose.translation), tuple(far), 0.045))
    return dict(asset=a, zh='演武場圍籬出入口（樹杈樁兩根、活動橫桿）', main=objs, pole=bar, grass=tufts, earth=soil, solid=solid, ref=REF + 'entrance-three-view-cand-4.png',
                origin='middle of the opening, z = 0 on the ground; the forked posts stand at x = -1.25 and +1.25, the yard lies behind (+Y)',
                note='The pole is an object of its own (QP06a_Gate_A_Pole_LODn), its pivot in the left fork: shown open. To close: rotation 0, height closed_pole_z_m. Rails come in from outside, axes 0.72 and 0.30 m up.',
                info=dict(rail_axis_heights_m=[Z_UP, Z_LOW], grid_m=2.5, clear_width_m=2.26, closed_pole_z_m=round(zc, 3), open_pole=dict(location_m=[round(x, 3), 0.0, round(z - low, 3)], rotation_deg='Z 94, then Y (its own) %.2f' % (tilt * 180 / pi))))


def build(n):
    K.Buf.grids, K.Buf.count = {}, 0
    d = rail(n) if n.startswith('Rail') else gate(n) if n.startswith('Gate') else post(n)
    d['grids'] = dict(K.Buf.grids)
    return d


def run_layout():
    """A stretch of the fence as it stands round the yard: the entrance, bays that follow the bend, the corner. [(piece, position, turn in degrees)]"""
    out = [('Gate_A', (-1.25, 0, 0), 0), ('Rail_C', (-3.75, 0, 0), 180), ('Post_B', (-5.0, 0, 0), 180)]
    p, a = [0.0, 0.0], 0.0
    for r, q in (('Rail_A', 'Post_A'), ('Rail_B', 'Post_B'), ('Rail_C', 'Post_C'), ('Rail_A', 'Post_D')):
        c, s = cos(radians(a)), sin(radians(a))
        out.append((r, (p[0] + 1.25 * c, p[1] + 1.25 * s, 0), a))
        p = [p[0] + 2.5 * c, p[1] + 2.5 * s]
        nxt = a + 9.0
        out.append((q, (p[0], p[1], 0), a + 4.5))
        a = nxt
    # the last post of these bays is a corner: the fence turns 90 degrees round the yard
    out[-1] = ('Corner_A', out[-1][1], a - 9.0 + 90)
    a = a - 9.0 + 90
    c, s = cos(radians(a)), sin(radians(a))
    out += [('Rail_B', (p[0] + 1.25 * c, p[1] + 1.25 * s, 0), a), ('Post_D', (p[0] + 2.5 * c, p[1] + 2.5 * s, 0), a)]
    return out


if __name__ == '__main__':                                                        # blender -b -P qp06a.py: writes the stretch of fence for the Unity check
    f = Path(__file__).resolve().parents[3] / 'art/previews/qingxi-bamboo-flowers-c/QP06a/unity/layout.txt'
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(''.join(f'{n} {p[0]:.4f} {p[1]:.4f} {t:.2f}\n' for n, p, t in run_layout()), encoding='utf-8', newline='\n')
    print(f.read_text())
