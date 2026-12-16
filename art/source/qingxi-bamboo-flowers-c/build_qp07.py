"""QP07 field-edge bamboo stakes (pack: C-150h-bamboo-wood-flowers.md, batch one; reference art/references/QP07/prompt.txt,
stakes-three-view-cand-3.png; design views A1, A2).

Items: Stake_A ... Stake_E (thick culms, 8-11 cm across, 0.9-1.3 m high, each different), Rope_A / Rope_B (2 m of hemp
rope hanging between two stakes).
Every stake has its top cut on a slant and hollow, and two bands of rope (four turns each) at z = 0.80 and 0.30 m,
the upper one with a short lead on each side. The ropes are made to hang between two stakes 2 m apart (centre to centre) with their ends at
z = 0.80 m: their lowest point is at z = 0, so place them at z = mountOffsetZ.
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

ROPE_Z = 0.80
ROPE_R = 0.0062
ITEMS = ('Stake_A', 'Stake_B', 'Stake_C', 'Stake_D', 'Stake_E', 'Rope_A', 'Rope_B')
#            look,     h,    diam,  cane, slant, crack, lean,           node step, note
STAKES = {
    'Stake_A': ('old', 1.24, 0.104, 5, 48, None, (0.0, 0.0), 0.27, '枯黃老竹，最高的一根，斜切口朝左前。'),
    'Stake_B': ('green', 1.02, 0.088, 12, 40, None, (0.02, 0.0), 0.24, '青竹，節下白粉最明顯，略往右傾。'),
    'Stake_C': ('yellow', 1.13, 0.096, 18, 52, (2.2, 0.18, 0.78, 0.18), (0.0, -0.015), 0.26, '黃竹，有一道從 0.2 m 到 0.8 m 的直裂縫。'),
    'Stake_D': ('green', 0.93, 0.082, 7, 44, None, (-0.025, 0.01), 0.22, '細一點的青竹，最矮，往左後歪。'),
    'Stake_E': ('grey', 1.30, 0.110, 20, 38, (4.6, 0.30, 0.62, 0.14), (0.0, 0.0), 0.29, '曬到灰白的老竹，最粗最高，褐斑多，有一道短裂縫。'),
}
NAMES = {'Stake_A': '田邊竹樁 A', 'Stake_B': '田邊竹樁 B', 'Stake_C': '田邊竹樁 C', 'Stake_D': '田邊竹樁 D',
         'Stake_E': '田邊竹樁 E', 'Rope_A': '樁間麻繩 A', 'Rope_B': '樁間麻繩 B'}


def stake(item):
    look, h, dia, cane, slant, crack, lean, step, note = STAKES[item]
    seed = 700 + ITEMS.index(item) * 17
    rnd = random.Random(seed)
    r = dia / 2
    ax = Vector((lean[0], lean[1], 1.0))
    L = h / ax.normalized().z
    o = Q.culm(f'{item}_Culm', look, (0, 0, 0), ax, L, r, r * rnd.uniform(0.88, 0.94), cane=cane, node_step=step,
               top='slant', top_slant=slant, top_phi=rnd.uniform(0, 6.28), seed=seed, crack=crack, sides=16, seg=0.05,
               bend=(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.008, 0.008), 0), wall=0.16)
    objs = [o]
    # two bands of rope as in A1 / A2: four tight turns at the rope height (with a short lead off each side, towards
    # the neighbouring stakes) and four lower down at z = 0.30 m
    ax_n = ax.normalized()
    for k, zb in enumerate((ROPE_Z, 0.30)):
        c = ax_n * (zb / ax_n.z)
        rr = r * (1 - 0.1 * zb / h) + 0.0005
        objs += Q.wrap_ring(f'{item}_Band{k}', c, ax_n, rr, turns=4, rope_r=ROPE_R, seed=seed + k)
        if k == 0:
            for side in (-1, 1):
                p0 = c + Vector((side * (rr + ROPE_R * 0.9), -0.002 * side, ROPE_R * side * 1.1))
                pts = [p0 + Vector((side * 0.006 * j, -0.0006 * j, -0.00035 * j * j)) for j in range(0, 11)]
                objs.append(Q.rope_tube(f'{item}_Lead{side:+d}', pts, ROPE_R, twist_seed=seed + side))
    return objs, note, (h, dia)


def rope(item):
    seed = 790 + (item == 'Rope_B') * 7
    sag = 0.075 if item == 'Rope_A' else 0.12
    half = 1.0 - 0.06   # ends stop at the stake's wrap
    rope_o = Q.sag_rope(f'{item}_Rope', (-half, 0, sag), (half, 0, sag), sag=sag, rope_r=ROPE_R, seed=seed, n=56)
    objs = [rope_o]
    if item == 'Rope_B':   # an extra short twist of rope knotted on near one end, wound round the hanging rope
        fl = list(rope_o['qp_pts'])
        line = [Vector(fl[i:i + 3]) for i in range(0, len(fl), 3)]

        def axis_at(x):   # the rope's centre line at x
            for a_, b_ in zip(line, line[1:]):
                if a_.x <= x <= b_.x:
                    return a_.lerp(b_, (x - a_.x) / (b_.x - a_.x))
            return line[-1]
        rr = ROPE_R + ROPE_R * 0.95 + 0.0014   # just off the rope surface, so no face lies on it
        pts = []
        for i in range(30):
            q = i * 0.42
            x = half - 0.14 + 0.0016 * q
            c = axis_at(x)
            pts.append(c + Vector((0, math.cos(q), math.sin(q))) * rr)
        objs.append(Q.rope_tube(f'{item}_Knot', pts, ROPE_R * 0.95, twist_seed=seed + 3))
    note = ('樁間麻繩 A：繩子微微垂 7.5 cm。' if item == 'Rope_A' else '樁間麻繩 B：垂得多一點（12 cm），靠右端多纏了一個結。')
    return objs, note, sag


def build(item):
    if item.startswith('Stake'):
        objs, note, (h, dia) = stake(item)
        meta = {'name_zh': NAMES[item], 'collision': True, 'atlas': 1024,
                'size': f'高 {h:.2f} m、徑 {dia * 100:.1f} cm', 'note': note + '頂端斜切中空、看得到竹壁和下面的節；麻繩纏兩道：z = 0.80 m 和 0.30 m 各四圈，上面那道兩邊各留一小段接樁間的繩。'}
        if any(STAKES[item][6]):
            meta['origin_axis'] = '原點在樁腳中心；樁身傾斜，外框中心偏離原點，model_info 寫在 origin_x_centre_m。'
    else:
        objs, note, sag = rope(item)
        meta = {'name_zh': NAMES[item], 'collision': False, 'atlas': 1024, 'size': '長 1.88 m（兩樁中心距 2 m）、繩徑 1.2 cm',
                'note': note, 'collision_note': 'a rope between two stakes, never blocks the way',
                'mountOffsetZ': round(ROPE_Z - sag, 3),
                'origin': 'centre of the rope at its lowest point, z = 0; place at z = mountOffsetZ so both ends sit at 0.80 m on the stake wraps'}
    Q.ground(objs)
    return None, objs, [], meta
