"""QP04a low bamboo fence by a vegetable bed (pack: C-150h-bamboo-wood-flowers.md, batch one; reference
art/references/QP04a/prompt.txt, lowfence-three-view-cand-1.png; design views E2, H2).

Items: Straight_A / Straight_B / Straight_C (2 m), Corner (two 1 m arms), End (2 m, closes the run).
Every section is 0.6-0.7 m high with two rails at z = 0.2 and 0.5 m in front of the stakes. A section ends in HALF a
stake on each side: the same joint stake (JOINT below) is built once, put at x = -1 and x = +1 and cut down the middle,
so two sections side by side make one whole stake, and the rails meet under its lashing. Thin pickets stand behind the
rails between the stakes; the stakes and the rails are tied with X lashings of hemp, four or five turns and a knot.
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

RAIL_Z = (0.20, 0.50)
R_JOINT = 0.031        # joint stake radius
R_RAIL = 0.0185        # rail radius at the joints (the rails of neighbouring sections meet here)
RAIL_Y = -(R_JOINT + R_RAIL)
ITEMS = ('Straight_A', 'Straight_B', 'Straight_C', 'Corner', 'End')
NAMES = {'Straight_A': '低竹籬直段 A', 'Straight_B': '低竹籬直段 B', 'Straight_C': '低竹籬直段 C',
         'Corner': '低竹籬轉角', 'End': '低竹籬端頭'}


def joint_assembly(tag):
    """The joint stake at x = 0 with its two lashings (same in every section, so the halves match)."""
    post = Q.culm(f'{tag}_JointStake', 'old', (0, 0, 0), (0, 0, 1), 0.69, R_JOINT, 0.028, cane=3, node_step=0.22,
                  v_off=0.41, top='slant', top_slant=42, top_phi=math.radians(200), seed=401, bend=(0.004, 0, 0), tone=0.35)
    objs = [post]
    for k, z in enumerate(RAIL_Z):
        ps = Q.centre_on(post, 2, z)
        objs += Q.lashing(f'{tag}_JointLash{k}', ps, (0, 0, 1), (R_JOINT, R_JOINT), (ps.x, RAIL_Y, z), (1, 0, 0),
                          (R_RAIL, R_RAIL), turns=(3, 2), rope_r=0.0036, seed=410 + k, tails=k == 1)
    return objs


def half_joint(tag, x, keep_neg):
    objs = Q.move(joint_assembly(tag), offset=(x, 0, 0))
    return Q.clip(objs, (x, 0, 0), (1, 0, 0) if keep_neg else (-1, 0, 0))


def rail(name, look, x0, x1, z, cane, seed, sag=0.008, r_mid=None, ends=('cap', 'cap'), y0=RAIL_Y, y1=RAIL_Y):
    """A rail from x0 to x1 (round, bent a little downwards in the middle)."""
    rnd = random.Random(seed)
    L = x1 - x0
    r_mid = r_mid or R_RAIL * rnd.uniform(0.92, 1.08)
    return Q.culm(name, look, (x0, y0, z), (L, y1 - y0, 0), math.hypot(L, y1 - y0), R_RAIL, R_RAIL * rnd.uniform(0.9, 1.0),
                  cane=cane, node_step=rnd.uniform(0.26, 0.34), bend=(0, 0, -sag), sides=12,
                  seg=0.06, bottom=ends[0], top=ends[1], top_slant=35, bottom_slant=35, seed=seed)


def stake(name, look, x, h, r, cane, seed, y=0.0, top='slant', lean=(0.0, 0.0), crack=None, phi=None, bend_y=True):
    rnd = random.Random(seed)
    ax = Vector((lean[0], lean[1], 1.0))
    return Q.culm(name, look, (x, y, 0), ax, h / ax.normalized().z, r, r * rnd.uniform(0.86, 0.94), cane=cane,
                  node_step=rnd.uniform(0.18, 0.26), top=top, top_slant=rnd.uniform(36, 52),
                  top_phi=phi if phi is not None else rnd.uniform(0, 6.28), seed=seed, crack=crack,
                  bend=(rnd.uniform(-0.006, 0.006), rnd.uniform(-0.004, 0.004) if bend_y else 0.0, 0))


def pickets(tag, xs, seed, looks, hmin=0.50, hmax=0.62, rmin=0.010, rmax=0.016, skip=(), lean_at=None, broken_at=None,
            lash=True, rails=None):
    """Thin pickets standing just behind the rails, with small lashings on about half of them."""
    rnd = random.Random(seed)
    objs = []
    for i, x in enumerate(xs):
        if i in skip:
            continue
        r = rnd.uniform(rmin, rmax)
        h = rnd.uniform(hmin, hmax)
        y = RAIL_Y + R_RAIL + r - 0.002   # pressed against the back of the rails
        lean = (0.0, 0.0)
        if lean_at is not None and i == lean_at:
            lean = (0.16, 0.03)
            h *= 1.01
        top = 'broken' if broken_at is not None and i == broken_at else rnd.choice(('slant', 'slant', 'flat'))
        if top == 'broken':
            h *= 0.72
        o = stake(f'{tag}_Picket{i:02d}', looks[i % len(looks)], x, h, r, cane=rnd.randrange(22), seed=seed * 31 + i,
                  y=y, top=top, lean=lean, bend_y=False)
        objs.append(o)
        if lash and rails:   # as in E2 / H2: every picket tied to both rails (the top tie only where the picket is tall enough)
            for kk in (0, 1):
                if RAIL_Z[kk] < h - 0.10 and not (kk == 1 and rnd.random() < 0.12):
                    objs += Q.tie(f'{tag}_PLash{i:02d}_{kk}', o, rails[kk], RAIL_Z[kk], (r, r), (R_RAIL, R_RAIL), turns=(2, 1),
                                  rope_r=0.0026, seed=seed * 7 + i * 2 + kk, tails=rnd.random() < 0.3, loop_n=22, sides=5)
    return objs


def straight(tag, seed, mid_look, n_pick, pick_looks, skip=(), lean_at=None, broken_at=None, mid_h=0.66, crack=False,
             rail_looks=('yellow', 'old'), mid_r=0.029):
    rnd = random.Random(seed)
    objs = half_joint(tag + 'L', -1.0, keep_neg=False) + half_joint(tag + 'R', 1.0, keep_neg=True)
    xm = rnd.uniform(-0.06, 0.06)
    rails = []
    for k, z in enumerate(RAIL_Z):
        rails.append(rail(f'{tag}_Rail{k}', rail_looks[k], -1.0, 1.0, z, cane=rnd.randrange(22), seed=seed * 10 + k,
                          sag=rnd.uniform(0.004, 0.012)))
    objs += rails
    ym = RAIL_Y + R_RAIL + mid_r - 0.001
    cr = (rnd.uniform(0, 6.28), 0.08, 0.42, 0.22) if crack else None
    mid = stake(f'{tag}_MidStake', mid_look, xm, mid_h, mid_r, cane=rnd.randrange(22), seed=seed * 3 + 1, y=ym, crack=cr)
    objs.append(mid)
    for k, z in enumerate(RAIL_Z):
        objs += Q.tie(f'{tag}_MidLash{k}', mid, rails[k], z, (mid_r, mid_r), (R_RAIL, R_RAIL), turns=(3, 2), rope_r=0.0036,
                      seed=seed * 5 + k, tails=k == 1)
    # pickets: evenly but not exactly spaced, kept off the stakes
    xs = []
    for i in range(n_pick):
        x = -1.0 + 2.0 * (i + 0.5) / n_pick + rnd.uniform(-0.025, 0.025)
        if abs(x - xm) < 0.07 or abs(x) > 0.93:
            x += 0.075 if x >= xm else -0.075
            if abs(x) > 0.93:
                continue
        xs.append(x)
    objs += pickets(tag, xs, seed, pick_looks, skip=skip, lean_at=lean_at, broken_at=broken_at, rails=rails)
    return objs


def corner(tag, seed):
    """A whole corner stake at the origin; one 1 m arm along +x (front -y) and one along +y (front -x), each ending in
    half a joint stake. The rails of the +y arm sit on the outside of the corner stake, butting against the +x rails."""
    rnd = random.Random(seed)
    Rc = 0.034
    cs = stake(f'{tag}_CornerStake', 'old', 0.0, 0.72, Rc, cane=9, seed=seed, top='slant', phi=math.radians(225))
    objs = [cs]
    yr = RAIL_Y   # the rails press a little into the thicker corner stake
    rx = []
    for k, z in enumerate(RAIL_Z):   # +x arm: overhangs the corner a little, slanted hollow end showing
        rx.append(rail(f'{tag}_RailX{k}', ('yellow', 'old')[k], -(Rc + 2 * R_RAIL + 0.03), 1.0, z, cane=rnd.randrange(22),
                       seed=seed * 10 + k, sag=0.005, ends=('slant', 'cap')))
        objs.append(rx[-1])
        objs += Q.tie(f'{tag}_CLashX{k}', cs, rx[-1], z, (Rc, Rc), (R_RAIL, R_RAIL), turns=(3, 2), rope_r=0.0036,
                      seed=seed * 5 + k, tails=k == 1)
    xr = RAIL_Y
    rise = 0.065   # the +y rails start this much higher at the corner (clear of the +x lashings) and reach the joint height at y = 1
    for k, z in enumerate(RAIL_Z):   # +y arm on the outside (-x) of the corner stake
        y_start = yr + 2 * R_RAIL + 0.002
        o = Q.culm(f'{tag}_RailY{k}', ('old', 'yellow')[k], (RAIL_Y, y_start, z + rise), (0.0, 1.0 - y_start, -rise),
                   math.sqrt((1.0 - y_start) ** 2 + rise ** 2), R_RAIL, R_RAIL * 0.95,
                   cane=rnd.randrange(22), node_step=0.3, bend=(0, 0, -0.004), bottom='slant', bottom_slant=30, top='cap',
                   seed=seed * 13 + k)
        objs.append(o)
        objs += Q.tie(f'{tag}_CLashY{k}', cs, o, z + rise, (Rc, Rc), (R_RAIL, R_RAIL), turns=(2, 1), rope_r=0.0034,
                      seed=seed * 9 + k, tails=False, knot=False)
    # a few pickets on each arm (the +y arm's are built on -x and turned -90 degrees: front -x, running +y)
    objs += pickets(tag + 'X', [0.15, 0.28, 0.41, 0.54, 0.67, 0.80, 0.90], seed + 1, ('old', 'yellow', 'green'), rails=rx)
    py = pickets(tag + 'Y', [-0.17, -0.30, -0.43, -0.56, -0.69, -0.81, -0.91], seed + 2, ('old', 'grey'), lash=False)
    objs += Q.move(py, rot_z=math.radians(-90))
    jx = Q.move(joint_assembly(tag + 'JX'), offset=(1.0, 0, 0))
    objs += Q.clip(jx, (1.0, 0, 0), (1, 0, 0))
    jy = Q.move(joint_assembly(tag + 'JY'), rot_z=math.radians(-90))
    jy = Q.move(jy, offset=(0, 1.0, 0))
    objs += Q.clip(jy, (0, 1.0, 0), (0, 1, 0))
    return objs


def end(tag, seed):
    """2 m: half a joint stake at x = -1, a whole end stake at x = +0.95; the rails run a few cm past it and end in a
    slanted, hollow cut."""
    rnd = random.Random(seed)
    objs = half_joint(tag + 'L', -1.0, keep_neg=False)
    xe = 0.95
    Re = 0.033
    es = stake(f'{tag}_EndStake', 'old', xe, 0.71, Re, cane=14, seed=seed + 3, y=RAIL_Y + R_RAIL + Re - 0.001,
               phi=math.radians(20))
    xm = rnd.uniform(-0.05, 0.03)
    ms = stake(f'{tag}_MidStake', 'yellow', xm, 0.64, 0.028, cane=17, seed=seed + 4, y=RAIL_Y + R_RAIL + 0.027)
    objs += [es, ms]
    rails = []
    for k, z in enumerate(RAIL_Z):
        rails.append(rail(f'{tag}_Rail{k}', ('old', 'yellow')[k], -1.0, xe + Re + 0.05 + 0.02 * k, z, cane=rnd.randrange(22),
                          seed=seed * 10 + k, sag=0.007, ends=('cap', 'slant')))
        objs.append(rails[-1])
        for st_, rs_, nm in ((es, Re, 'E'), (ms, 0.028, 'M')):
            objs += Q.tie(f'{tag}_{nm}Lash{k}', st_, rails[-1], z, (rs_, rs_), (R_RAIL, R_RAIL), turns=(3, 2), rope_r=0.0036,
                          seed=seed * 5 + k + (7 if nm == 'E' else 0), tails=k == 1)
    xs = [x for x in (-0.86, -0.73, -0.60, -0.46, -0.32, -0.18, 0.12, 0.25, 0.38, 0.51, 0.64, 0.77, 0.86)]
    objs += pickets(tag, xs, seed + 9, ('yellow', 'green', 'old'), rails=rails)
    return objs


def build(item):
    if item == 'Straight_A':
        objs = straight('SA', 11, 'yellow', 14, ('old', 'yellow', 'old', 'green', 'old'))
        note = '低竹籬直段 A：中樁黃竹，14 根細直條，每根都綁在上下兩道橫竹。'
    elif item == 'Straight_B':
        objs = straight('SB', 23, 'green', 13, ('old', 'yellow', 'grey', 'green'), lean_at=6, mid_h=0.70, mid_r=0.031,
                        rail_looks=('old', 'yellow'))
        note = '低竹籬直段 B：中樁是較粗的青竹、比較高，一根直條往右歪。'
    elif item == 'Straight_C':
        objs = straight('SC', 37, 'old', 15, ('grey', 'old', 'grey', 'yellow'), skip=(3, 4), broken_at=8, mid_h=0.62,
                        crack=True, rail_looks=('grey', 'old'))
        note = '低竹籬直段 C：最舊的一段，中樁有一道直裂縫，少了兩根直條，一根直條頂端斷掉。'
    elif item == 'Corner':
        objs = corner('CO', 51)
        note = '低竹籬轉角：轉角整根粗樁，+x 和 +y 各一條 1 m 的臂，臂端是半根接頭樁；+y 臂的正面朝 -x（接直段時把直段轉 -90°），它的橫竹在轉角樁外側、靠轉角那頭高 6.5 cm，往接頭降到 z = 0.2、0.5 m。'
    elif item == 'End':
        objs = end('EN', 63)
        note = '低竹籬端頭：x = -1 是半根接頭樁，右端一根整樁收尾，橫竹伸出樁外幾公分、斜切中空。'
    else:
        raise KeyError(item)
    meta = {
        'name_zh': NAMES[item], 'collision': True, 'atlas': 2048,
        'size': {'Corner': '兩條臂各 1 m、高約 0.72 m', 'End': '長約 2.05 m、高約 0.71 m'}.get(item, '長 2 m、高約 0.62–0.70 m'),
        'note': note + '橫竹在 z = 0.2、0.5 m；接頭是半根樁，兩段相接剛好一整根。',
    }
    if item in ('Corner', 'End'):
        meta['origin_axis'] = ('原點在轉角樁的樁腳中心，兩條臂往 +x、+y。' if item == 'Corner' else
                               '原點在段的中心線（x = 0），x = -1 是接頭；右邊的收尾樁和伸出的橫竹讓外框不置中。')
    Q.ground(objs)
    return None, objs, [], meta
