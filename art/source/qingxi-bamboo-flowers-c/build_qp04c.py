"""QP04c dense upright bamboo fence round a yard (pack: C-150h-bamboo-wood-flowers.md, batch one; reference
art/references/QP04c/prompt.txt, densefence-three-view-cand-3.png; design views P3 right, N1 left).

Items: Straight_A / Straight_B (2 m), Gap (2 m, canes missing, one snapped, two leaning hard), End (2 m, closes the run).
About 1.3 m high. Thin canes 2.5-4 cm across stand side by side, a finger's width apart at most, their tops uneven between
1.15 and 1.40 m, some cut on a slant, some split. Two rails at z = 0.35 and 1.0 m run along the BACK (+y) and are tied
to every fourth cane or so. Each section ends in HALF a thicker joint cane (see build_qp04a).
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

RAIL_Z = (0.35, 1.00)
R_RAIL = 0.019
R_JOINT = 0.024
RAIL_Y = R_RAIL - 0.003           # the canes' backs are on y = 0, the rails press against them
JGAP = 0.0035                     # the joint cane stands just clear of the rails (their cut ends at the joint must not overlap)
ITEMS = ('Straight_A', 'Straight_B', 'Gap', 'End')
NAMES = {'Straight_A': '密直竹籬直段 A', 'Straight_B': '密直竹籬直段 B', 'Gap': '密直竹籬缺幾根', 'End': '密直竹籬端頭'}
LOOKS = ('yellow', 'old', 'yellow', 'green', 'old', 'grey', 'yellow')


def cane(name, look, x, r, h, seed, top='slant', lean=0.0, lean_y=0.0, crack=None):
    rnd = random.Random(seed)
    ax = Vector((lean, lean_y, 1.0))
    L = h / ax.normalized().z
    return Q.culm(name, look, (x, -r + 0.0015, 0), ax, L, r, r * rnd.uniform(0.85, 0.95), cane=rnd.randrange(22),
                  node_step=rnd.uniform(0.20, 0.30), top=top, top_slant=rnd.uniform(35, 58), top_phi=rnd.uniform(0, 6.28),
                  seed=seed, sides=8, seg=0.09, crack=crack, jag=rnd.uniform(0.04, 0.09),
                  bend=(rnd.uniform(-0.002, 0.002), 0.0, 0.0))


def joint_assembly(tag):
    post = Q.culm(f'{tag}_JointCane', 'old', (0, -R_JOINT - JGAP, 0), (0, 0, 1), 1.34, R_JOINT, 0.021, cane=11,
                  node_step=0.26, v_off=0.18, top='slant', top_slant=46, top_phi=math.radians(250), seed=461, sides=10,
                  bend=(0.004, 0, 0), tone=0.5)
    objs = [post]
    for k, z in enumerate(RAIL_Z):
        ps = Q.centre_on(post, 2, z)
        objs += Q.lashing(f'{tag}_JLash{k}', ps, (0, 0, 1), (R_JOINT, R_JOINT), (ps.x, RAIL_Y, z), (1, 0, 0),
                          (R_RAIL, R_RAIL), turns=(2, 2), rope_r=0.0034, seed=470 + k, tails=False)
    return objs


def half_joint(tag, x, keep_neg):
    objs = Q.move(joint_assembly(tag), offset=(x, 0, 0))
    return Q.clip(objs, (x, 0, 0), (1, 0, 0) if keep_neg else (-1, 0, 0))


def row(tag, seed, x0, x1, missing=(), snapped=(), leaning=(), split=()):
    """The canes between x0 and x1 (exclusive of the joint canes), returned with their x and radius."""
    rnd = random.Random(seed)
    out, info = [], []
    x = x0
    i = 0
    while True:
        r = rnd.uniform(0.0125, 0.020)
        tied = i % 4 == seed % 4   # ties() lashes every fourth cane: leave room for the cord on both sides
        x += r + rnd.uniform(0.004, 0.008) + (0.011 if tied else 0.0)
        if x + r > x1:
            break
        if i not in missing:
            h = rnd.uniform(1.15, 1.40)
            top = 'broken' if (i in split or rnd.random() < 0.12) else ('slant' if rnd.random() < 0.7 else 'flat')
            lean = 0.0
            if i in leaning:
                lean = rnd.choice((-1, 1)) * rnd.uniform(0.10, 0.16)
            crack = (rnd.uniform(0, 6.28), 0.2, 0.9, 0.2) if i in split else None
            if i in snapped:   # broken half way; the upper piece leans against the next canes
                hb = rnd.uniform(0.62, 0.78)
                out.append(cane(f'{tag}_Cane{i:02d}', LOOKS[i % len(LOOKS)], x, r, hb, seed * 50 + i, top='broken'))
                up = Q.culm(f'{tag}_Cane{i:02d}_Top', LOOKS[i % len(LOOKS)], (x + 0.01, -r - 0.004, hb - 0.03),
                            (0.45, -0.12, 1.0), h - hb, r * 0.92, r * 0.85, cane=rnd.randrange(22), node_step=0.25,
                            bottom='broken', top='slant', top_slant=45, seed=seed * 50 + i + 999, sides=8, seg=0.09, jag=0.06)
                out.append(up)
            else:
                out.append(cane(f'{tag}_Cane{i:02d}', LOOKS[i % len(LOOKS)], x, r, h, seed * 50 + i, top=top, lean=lean, crack=crack))
            info.append((x, r, h if i not in snapped else hb, lean, out[-1] if i not in snapped else out[-2]))
        x += r + (0.011 if tied else 0.0)
        i += 1
    return out, info


def rails(tag, seed, x0=-1.0, x1=1.0, ends=('cap', 'cap'), looks=('old', 'yellow')):
    rnd = random.Random(seed)
    return [Q.culm(f'{tag}_Rail{k}', looks[k], (x0, RAIL_Y, z), (1, 0, 0), x1 - x0, R_RAIL, R_RAIL * rnd.uniform(0.9, 1.0),
                   cane=rnd.randrange(22), node_step=rnd.uniform(0.28, 0.36), bend=(0, 0, -rnd.uniform(0.003, 0.01)),
                   bottom=ends[0], top=ends[1], top_slant=35, bottom_slant=35, seed=seed * 10 + k, sides=10)
            for k, z in enumerate(RAIL_Z)]


def ties(tag, seed, info, rails, every=4):
    """A lashing between a cane and each rail on about every fourth cane."""
    rnd = random.Random(seed)
    objs = []
    for i, (x, r, h, lean, o) in enumerate(info):
        if abs(lean) > 0.05 or i % every != (seed % every):
            continue
        for k, z in enumerate(RAIL_Z):
            if z > h - 0.10:
                continue
            objs += Q.tie(f'{tag}_Tie{i:02d}_{k}', o, rails[k], z, (r, r), (R_RAIL, R_RAIL), turns=(2, 1), rope_r=0.0028,
                          seed=seed * 300 + i * 2 + k, tails=False, knot=rnd.random() < 0.5, loop_n=20, sides=5)
    return objs


def section(tag, seed, missing=(), snapped=(), leaning=(), split=(), rail_looks=('old', 'yellow')):
    objs = half_joint(tag + 'L', -1.0, keep_neg=False) + half_joint(tag + 'R', 1.0, keep_neg=True)
    rs = rails(tag, seed, looks=rail_looks)
    objs += rs
    cs, info = row(tag, seed, -1.0 + R_JOINT, 1.0 - R_JOINT, missing, snapped, leaning, split)
    objs += cs
    objs += ties(tag, seed, info, rs)
    return objs


def end(tag, seed):
    objs = half_joint(tag + 'L', -1.0, keep_neg=False)
    xe, Re = 0.965, 0.026
    ec = Q.culm(f'{tag}_EndCane', 'old', (xe, -Re + 0.0015, 0), (0, 0, 1), 1.36, Re, 0.023, cane=19, node_step=0.27,
                top='slant', top_slant=44, top_phi=math.radians(70), seed=seed + 3, sides=10)
    objs.append(ec)
    rs = rails(tag, seed, x1=xe + Re + 0.05, ends=('cap', 'slant'), looks=('yellow', 'old'))
    objs += rs
    for k, z in enumerate(RAIL_Z):
        objs += Q.tie(f'{tag}_ELash{k}', ec, rs[k], z, (Re, Re), (R_RAIL, R_RAIL), turns=(2, 2), rope_r=0.0034,
                      seed=seed * 7 + k, tails=k == 1)
    cs, info = row(tag, seed, -1.0 + R_JOINT, xe - Re, leaning=(9,), split=(17,))
    objs += cs
    objs += ties(tag, seed, info, rs)
    return objs


def build(item):
    meta = {'name_zh': NAMES[item], 'collision': True, 'atlas': 2048}
    if item == 'Straight_A':
        objs = section('SA', 201, split=(12,))
        note = '密直竹籬直段 A：細竹一根挨一根，頂端高低不齊，一根頂端裂開。'
    elif item == 'Straight_B':
        objs = section('SB', 213, leaning=(20,), split=(7, 33), rail_looks=('yellow', 'grey'))
        note = '密直竹籬直段 B：一根往旁邊歪，兩根頂端裂開，背面的橫竹一黃一灰。'
    elif item == 'Gap':
        objs = section('GP', 227, missing=(14, 15, 16), snapped=(30,), leaning=(13, 26), split=(40,), rail_looks=('grey', 'old'))
        note = '密直竹籬缺幾根：中間少了三根留出一道縫，縫邊兩根歪斜，右邊一根從中間折斷、上半截斜靠在旁邊的竹子上。'
    elif item == 'End':
        objs = end('EN', 239)
        note = '密直竹籬端頭：x = -1 是半根接頭竹，右端一根粗竹收尾，背面的橫竹伸出幾公分斜切中空。'
        meta['origin_axis'] = '原點在段的中心線（x = 0），x = -1 是接頭；右邊的收尾竹和伸出的橫竹讓外框不置中。'
    else:
        raise KeyError(item)
    meta['size'] = '長 2 m、高約 1.15–1.40 m' if item != 'End' else '長約 2.04 m、高約 1.36 m'
    meta['note'] = note + '背面兩道橫竹在 z = 0.35、1.0 m，大約每四根綁一次；接頭是半根較粗的竹，兩段相接剛好一整根。'
    Q.ground(objs)
    return None, objs, [], meta
