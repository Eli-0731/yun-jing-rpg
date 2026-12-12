"""QP04b crossed bamboo fence, a diamond lattice of split bamboo, often with a bean vine (pack: C-150h-bamboo-wood-flowers.md,
batch one; reference art/references/QP04b/prompt.txt, crossfence-three-view-cand-3.png; design views H3 right, E1 left).

Items: Straight_A / Straight_B (2 m), Vine_A / Vine_B (2 m with a climbing bean), End (2 m, closes the run).
1.2 m high; rails at z = 0.35 and 1.0 m. Split laths run diagonally both ways (a diamond about 25 cm across) between the
posts and the rails, the two directions one in front of the other, every crossing tied with a small X of hemp. The
lattice repeats every 2 m, so its lines run on across the joint; a section ends in HALF a joint post (see build_qp04a).
"""
from pathlib import Path
import math
import random
import sys
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qp_bamboo as Q   # noqa: E402
import qp_plants as P   # noqa: E402

RAIL_Z = (0.35, 1.00)
R_JOINT = 0.034
R_RAIL = 0.020
LW, LT = 0.022, 0.0065          # lath width and thickness
Y_BACK = -(R_JOINT + LT * 0.5) - 0.0008   # back laths just clear of the posts (their cut ends at the joint must not overlap)
Y_FRONT = Y_BACK - LT - 0.0045   # '/' laths in front of them, clear of the back ones' curve and node ridges
RAIL_Y = Y_FRONT - LT * 0.5 - R_RAIL - 0.0008   # rails just clear of the lattice, tied to the posts
STEP = 0.25                     # lattice line spacing along x
Z0, Z1 = 0.07, 1.015   # the lattice ends behind the top rail
ITEMS = ('Straight_A', 'Straight_B', 'Vine_A', 'Vine_B', 'End')
NAMES = {'Straight_A': '交叉竹籬直段 A', 'Straight_B': '交叉竹籬直段 B', 'Vine_A': '交叉竹籬帶豆藤 A',
         'Vine_B': '交叉竹籬帶豆藤 B', 'End': '交叉竹籬端頭'}


def joint_assembly(tag):
    post = Q.culm(f'{tag}_JointPost', 'old', (0, 0, 0), (0, 0, 1), 1.24, R_JOINT, 0.030, cane=8, node_step=0.27,
                  v_off=0.63, top='slant', top_slant=40, top_phi=math.radians(160), seed=421, bend=(0.005, 0.0, 0), tone=0.4)
    objs = [post]
    for k, z in enumerate(RAIL_Z):
        ps = Q.centre_on(post, 2, z)
        objs += Q.lashing(f'{tag}_JointLash{k}', ps, (0, 0, 1), (R_JOINT, R_JOINT), (ps.x, RAIL_Y, z), (1, 0, 0),
                          (R_RAIL, R_RAIL), turns=(3, 2), rope_r=0.0038, seed=430 + k, tails=k == 0)
    return objs


def half_joint(tag, x, keep_neg):
    objs = Q.move(joint_assembly(tag), offset=(x, 0, 0))
    return Q.clip(objs, (x, 0, 0), (1, 0, 0) if keep_neg else (-1, 0, 0))


def lattice(tag, seed, x0=-1.0, x1=1.0, broken=(), looks=('yellow', 'old', 'grey')):
    """The two families of laths, cut flush at x0 / x1, and a small X lashing at every crossing. `broken`: indices of
    '/' laths that are snapped short."""
    rnd = random.Random(seed)
    objs = []
    lines = {}
    for fam, y in ((1, Y_FRONT), (-1, Y_BACK)):   # fam 1: x - z = c  ('/'),  fam -1: x + z = c  ('\\')
        cs = [STEP * k for k in range(-20, 21)]
        for i, c in enumerate(cs):
            if fam == 1:   # x = z + c
                za, zb = max(Z0, x0 - c - 0.05), min(Z1, x1 - c + 0.05)
                pa, pb = Vector((za + c, y, za)), Vector((zb + c, y, zb))
            else:          # x = c - z
                za, zb = max(Z0, c - x1 - 0.05), min(Z1, c - x0 + 0.05)
                pa, pb = Vector((c - za, y, za)), Vector((c - zb, y, zb))
            if zb - za < 0.04:
                continue
            if fam == 1 and i in broken:   # snapped: only the lower part is left, ending ragged
                pb = pa.lerp(pb, 0.45)
            o = Q.lath(f'{tag}_Lath{fam:+d}_{i:02d}', looks[(i + (fam > 0)) % len(looks)], pa, pb, width=LW * rnd.uniform(0.9, 1.1),
                       thick=LT, cane=rnd.randrange(22), face=(0, -1, 0), seed=seed * 100 + i * 2 + (fam > 0))
            objs.append(o)
            lines[(fam, round(c, 4))] = (pa, pb)
    objs = Q.clip(objs, (x0, 0, 0), (-1, 0, 0))
    objs = Q.clip(objs, (x1, 0, 0), (1, 0, 0))
    # crossings
    e1 = Vector((1, 0, 1)).normalized()
    e2 = Vector((1, 0, -1)).normalized()
    n = 0
    for (fa, ca), (pa1, pb1) in lines.items():
        if fa != 1:
            continue
        for (fb, cb), (pa2, pb2) in lines.items():
            if fb != -1:
                continue
            x, z = (ca + cb) / 2, (cb - ca) / 2
            if not (x0 + 0.03 < x < x1 - 0.03 and Z0 + 0.03 < z < Z1 - 0.03):
                continue
            if not (min(pa1.z, pb1.z) + 0.02 < z < max(pa1.z, pb1.z) - 0.02):
                continue   # beyond a snapped lath
            hw = (LW / 2, LT / 2)
            objs += Q.lashing(f'{tag}_XL{n:03d}', (x, Y_BACK, z), e2, hw, (x, Y_FRONT, z), e1, hw,
                              turns=(2, 1), rope_r=0.0022, seed=seed * 1000 + n, tails=False, knot=False, loop_n=16, sides=5,
                              bite=1.25)
            n += 1
    return objs


def rails_and_mid(tag, seed, x0=-1.0, x1=1.0, ends=('cap', 'cap'), mid_look='yellow', mid_h=1.21, xm=None,
                  rail_looks=('yellow', 'old')):
    rnd = random.Random(seed)
    objs = []
    rails = []
    for k, z in enumerate(RAIL_Z):
        L = x1 - x0
        rails.append(Q.culm(f'{tag}_Rail{k}', rail_looks[k], (x0, RAIL_Y, z), (1, 0, 0), L, R_RAIL, R_RAIL * rnd.uniform(0.9, 1.0),
                           cane=rnd.randrange(22), node_step=rnd.uniform(0.28, 0.36), bend=(0, 0, -rnd.uniform(0.004, 0.012)),
                           bottom=ends[0], top=ends[1], top_slant=35, bottom_slant=35, seed=seed * 10 + k))
        objs.append(rails[-1])
    xm = rnd.uniform(-0.04, 0.04) if xm is None else xm
    rm = 0.032
    mid = Q.culm(f'{tag}_MidPost', mid_look, (xm, 0, 0), (0, 0, 1), mid_h, rm, rm * 0.9, cane=rnd.randrange(22),
                 node_step=rnd.uniform(0.24, 0.30), top='slant', top_slant=rnd.uniform(38, 50), top_phi=rnd.uniform(0, 6.28),
                 seed=seed * 3 + 1, bend=(rnd.uniform(-0.006, 0.006), 0, 0))
    objs.append(mid)
    for k, z in enumerate(RAIL_Z):
        objs += Q.tie(f'{tag}_MidLash{k}', mid, rails[k], z, (rm, rm), (R_RAIL, R_RAIL), turns=(3, 2), rope_r=0.0038,
                      seed=seed * 5 + k, tails=k == 0)
    return objs, xm, rails


def climb(start, moves, rnd, y=None):
    """A stem climbing the lattice in front of the front laths: from `start` it follows lattice lines, `moves` is a
    list of (direction +1 '/' or -1 '\\', length along the line in m); it twines loosely round the lath it follows."""
    y = Y_FRONT - LT * 0.5 - 0.006 if y is None else y
    p = Vector((start[0], y, start[1]))
    pts = [p.copy()]
    q0 = rnd.uniform(0, 6.28)
    for d, L in moves:
        e = Vector((d, 0, 1)).normalized()
        n = max(4, int(L / 0.025))
        for i in range(1, n + 1):
            f = i / n
            q = q0 + 6.28 * L / 0.11 * f
            c = p + e * (L * f)
            w = Vector((0, math.sin(q) * 0.006, 0)) + Vector((-e.z, 0, e.x)) * (math.cos(q) * 0.009)
            pts.append(c + w)
        p = p + e * L
        q0 += 6.28 * L / 0.11
    return pts


def droop(p0, d, L, rnd, n=8):
    """A loose tip hanging off: out along d, then curling down."""
    pts = [p0]
    v = d.normalized() * (L / n)
    for i in range(n):
        v = (v + Vector((0, -0.002, -0.006)) * (i / n)).normalized() * (L / n)
        pts.append(pts[-1] + v + Vector((rnd.uniform(-0.002, 0.002), 0, 0)))
    return pts


def vine_on(tag, seed, side):
    """A bean vine on one half of the section (side -1: x in [-0.95, -0.05], +1: [0.05, 0.95]): three stems rise
    from one foot, climb the lattice lines, run along the top rail and hang a loose tip; on side +1 the main stem first
    twines up the middle post. Kept inside the section so it never overlaps the neighbouring one."""
    rnd = random.Random(seed)
    stems = []
    yt = RAIL_Y - R_RAIL - 0.005     # along the front of the top rail
    if side < 0:
        f = (-0.72, 0.0)
        stems.append(climb(f, [(1, 0.18), (-1, 0.25), (1, 0.32), (-1, 0.22), (1, 0.30)], rnd, y=Y_FRONT - LT * 0.5 - 0.007))
        stems.append(climb((-0.70, 0.0), [(-1, 0.20), (1, 0.28), (-1, 0.30), (1, 0.18), (-1, 0.28)], rnd, y=Y_FRONT - LT * 0.5 - 0.019))
        stems.append(climb((-0.74, 0.0), [(1, 0.40), (1, 0.18), (-1, 0.45), (1, 0.20)], rnd, y=Y_FRONT - LT * 0.5 - 0.031))
        top = stems[0][-1]
        stems.append([top] + [Vector((top.x + 0.03 * i, yt, 1.0 + 0.012 * math.sin(i * 1.3))) for i in range(1, 14)])
        stems.append(droop(stems[3][-1], Vector((0.4, -0.3, 0.6)), 0.16, rnd))
        stems.append(droop(stems[1][-1], Vector((-0.3, -0.4, 0.7)), 0.14, rnd))
    else:
        xm = 0.0
        st = [Vector((0.06, RAIL_Y - 0.01, 0.0))] + P.helix_up((xm, 0.0), 0.032, 0.03, 0.78, 3.0, phase0=0.4, rnd=rnd)
        st += [Vector((0.06 + 0.035 * i, yt, 0.82 + 0.017 * i)) for i in range(1, 12)]
        stems.append(st)
        stems.append(climb((0.40, 0.0), [(1, 0.22), (-1, 0.20), (1, 0.30), (1, 0.25), (-1, 0.22)], rnd, y=Y_FRONT - LT * 0.5 - 0.007))
        stems.append(climb((0.42, 0.0), [(-1, 0.25), (1, 0.35), (-1, 0.15), (1, 0.30)], rnd, y=Y_FRONT - LT * 0.5 - 0.020))
        top = stems[1][-1]
        stems.append([top] + [Vector((min(top.x + 0.028 * i, 0.93), yt, 1.0 + 0.01 * math.sin(i))) for i in range(1, 10)])
        stems.append(droop(stems[3][-1], Vector((0.2, -0.3, 0.5)), 0.18, rnd))
    # nothing leaves the section's half
    lo, hi = (-0.96, -0.04) if side < 0 else (0.04, 0.96)
    stems = [[Vector((min(max(p.x, lo), hi), p.y, min(max(p.z, 0.0), 1.16))) for p in st] for st in stems]
    return P.vine(tag, stems, rnd, leaf_every=0.065, pods=10, flowers=8, yellow=3, leaf_size=1.4)


def straight(tag, seed, vine_side=0, broken=(), mid_look='yellow', rail_looks=('yellow', 'old')):
    objs = half_joint(tag + 'L', -1.0, keep_neg=False) + half_joint(tag + 'R', 1.0, keep_neg=True)
    o, xm, _ = rails_and_mid(tag, seed, mid_look=mid_look, rail_looks=rail_looks)
    objs += o
    objs += lattice(tag, seed, broken=broken)
    if vine_side:
        objs += vine_on(tag, seed + 5, vine_side)
    return objs


def end(tag, seed):
    """Half a joint post at x = -1, a whole end post at x = +0.96; the lattice stops at the end post and the rails run a
    few cm past it, cut on a slant."""
    objs = half_joint(tag + 'L', -1.0, keep_neg=False)
    xe, Re = 0.96, 0.036
    ep = Q.culm(f'{tag}_EndPost', 'old', (xe, 0, 0), (0, 0, 1), 1.26, Re, 0.032, cane=15, node_step=0.28,
                top='slant', top_slant=44, top_phi=math.radians(10), seed=seed + 2, bend=(0.004, 0, 0))
    objs.append(ep)
    o, xm, rails = rails_and_mid(tag, seed, x1=xe + Re + 0.06, ends=('cap', 'slant'), mid_look='green')
    objs += o
    for k, z in enumerate(RAIL_Z):
        objs += Q.tie(f'{tag}_ELash{k}', ep, rails[k], z, (Re, Re), (R_RAIL, R_RAIL), turns=(3, 2), rope_r=0.0038,
                      seed=seed * 7 + k, tails=k == 1)
    objs += lattice(tag, seed, x1=xe - 0.005)
    return objs


def build(item):
    meta = {'name_zh': NAMES[item], 'collision': True, 'atlas': 2048}
    if item == 'Straight_A':
        objs = straight('SA', 101)
        note = '交叉竹籬直段 A：中柱黃竹，菱格完整。'
    elif item == 'Straight_B':
        objs = straight('SB', 113, broken=(22,), mid_look='old', rail_looks=('old', 'grey'))
        note = '交叉竹籬直段 B：比較舊，橫竹偏灰，右邊一根斜竹條斷掉、只剩下半截。'
    elif item == 'Vine_A':
        objs = straight('VA', 127, vine_side=-1)
        note = '交叉竹籬帶豆藤 A：三根豆藤從左半邊的地面沿菱格竹條往上爬，到上橫竹再沿著橫竹走一段、垂下兩段藤尖，左半邊有葉、白紫小花和豆莢。'
        meta.update(double_sided=True, wind=True)
    elif item == 'Vine_B':
        objs = straight('VB', 139, vine_side=1, mid_look='green', rail_looks=('yellow', 'yellow'))
        note = '交叉竹籬帶豆藤 B：豆藤纏著中柱往上爬，越過上橫竹往右垂，右半邊有葉、花和豆莢；中柱是青竹。'
        meta.update(double_sided=True, wind=True)
    elif item == 'End':
        objs = end('EN', 151)
        note = '交叉竹籬端頭：x = -1 是半根接頭柱，右端一根整柱收尾，菱格停在柱前，橫竹伸出柱外斜切中空。'
        meta['origin_axis'] = '原點在段的中心線（x = 0），x = -1 是接頭；右邊的收尾柱和伸出的橫竹讓外框不置中。'
    else:
        raise KeyError(item)
    meta['size'] = '長 2 m、高約 1.2 m' if item != 'End' else '長約 2.06 m、高約 1.26 m'
    meta['note'] = note + '橫竹在 z = 0.35、1.0 m；菱格每 2 m 重複，接頭兩段的竹條線連得上；接頭是半根柱，兩段相接剛好一整根。'
    if meta.get('wind'):
        meta['note'] += '豆藤的葉子是單面網格（材質要雙面），頂點色和第二組 UV「Wind」同 undergrowth-c。'
    Q.ground(objs)
    return None, objs, [], meta
