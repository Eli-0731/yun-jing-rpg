"""QP05 woodsheds, the other three (pack: C-150h-bamboo-wood-flowers.md, batch two; references art/references/QP05/prompt.txt,
design views H2, H3, N1): QP05_Tile_A (small grey tiles, on field stones), QP05_Lean_A (forked posts, pole and bark roof,
logs lying along the wall), QP05_Half_A (bark shingles, two thirds of the wood already used).

  B=workspaces/tooling/blender-4.5.3-windows-x64/blender.exe        (from the repo root)
  $B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp05b.py -- grey|model <tile|lean|half> <out.blend>
  $B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp05b.py -- export <tile|lean|half>

The firewood, poles, ropes and boards are those of the board-roof shed (qp_wood.py, qp_lash.py); tiles, stones, forked
posts, bark sheets and twigs are in qp_roof.py. Everything rests on something: posts on stones or ground, beams in the
saddles or forks of the posts, rafters on the beams, battens on the rafters, roofing on the battens; every piece is let
down until it touches.
"""
from pathlib import Path
import json
import math
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qp_bamboo as Q   # noqa: E402
import qp_common as C   # noqa: E402
import qp_lash as K   # noqa: E402
import qp_roof as R   # noqa: E402
import qp_roof_mats as RM   # noqa: E402
import qp_wood as W   # noqa: E402
import qp_wood_mats as M   # noqa: E402

ROPE = 0.0046
# whole logs of three thicknesses besides the twelve split kinds of qp_wood
W.KINDS.update({'round_big': (0.098, []), 'round_mid': (0.076, []), 'round_small': (0.052, [])})
# chunks: split once or twice but never down to the heart, so they are blunt where a quarter is sharp
W.KINDS.update({'chunk': (0.100, [(90, 0.30), (205, 0.25)]), 'cheek': (0.108, [(90, -0.22)]), 'lump': (0.088, [(80, 0.42), (190, 0.45)])})
# the long logs of the lean-to: thin trunks and thick branches, 9 to 15 cm, a few split once
W.KINDS.update({f'pole_{i}': (r, []) for i, r in enumerate((0.074, 0.067, 0.060, 0.053, 0.047))})
W.KINDS.update({'pole_half': (0.068, [(90, 0.05)]), 'pole_flat': (0.066, [(90, -0.34)])})


def gpu(scene, samples=64):
    """Cycles on the graphics card (OptiX first), the CPU only when there is none."""
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.device = 'CPU'
    ad = bpy.context.preferences.addons.get('cycles')
    if ad is None:
        return 'CPU'
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL'):
        try:
            ad.preferences.compute_device_type = kind
        except TypeError:
            continue
        ad.preferences.get_devices()
        if any(d.type == kind for d in ad.preferences.devices):
            for d in ad.preferences.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'
            return kind
    return 'CPU'


C.enable_cycles_gpu = gpu   # the shared helper forces the CPU


# ------------------------------------------------------------------------------------------------- shared parts
def low(o):
    return min(v.co.z for v in o.data.vertices)


def drop(o):
    """Stand a piece on the ground."""
    return W.xform(o, Matrix.Translation((0, 0, -low(o))))


def saddle(yc, zc, br):
    """The top of a post hollowed for a beam of radius br that runs along x at height zc."""
    def f(x, y, z):
        dy = abs(y - yc)
        return min(zc - 0.010, zc - math.sqrt(max(0.0, (br + 0.001) ** 2 - dy * dy)))
    return f


def centre(o, axis, value, half=0.04):
    """Middle of a pole where it passes `value` on the axis (0 x, 1 y, 2 z)."""
    co = [v.co for v in o.data.vertices if abs(v.co[axis] - value) < half]
    c = sum(co, Vector()) / len(co)
    c[axis] = value
    return c


def fallen(pieces, mats, near, y=-0.62, reach=0.7, prefix='Fallen'):
    """Pieces of firewood on the ground, each pushed up to the shed until it touches. pieces: (kind, x, yaw, flat side
    in degrees, length, seed, age)."""
    out = []
    for i, (kind, x, yaw, flat, ln, sd, age) in enumerate(pieces):
        poly, r = W.section(kind, random.Random(sd))
        o = W.log(f'{prefix}_{i}', poly, r, ln, mats, sd, age=age, detail=1.1)
        W.xform(o, Matrix.Translation((x, y, 0.25)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.radians(flat + 90), 4, 'Y'))
        drop(o)
        W.settle(o, near, direction=(0, 1, 0), floor=False, reach_m=reach)
        near.append(W.tree(o)); out.append(o)
    return out


def dry():
    """The same wood for what fell in front only lately: the damp of the ground has hardly got into it. (split, bark, end)"""
    return M.split_mat('M_QP_WoodSplit.Dry', damp=0), RM.pine_mat('M_QP_BarkPine.Dry', damp=0.04), M.end_mat('M_QP_WoodEnd.Dry', damp=0)


def flakes(xs, mats, near, seed, y=-0.72, reach=0.7):
    """Bits of bark and splinters on the ground, pushed up to what lies there."""
    rnd, out = random.Random(seed), []
    for i, x in enumerate(xs):
        args = (rnd.uniform(0.018, 0.036), rnd.uniform(0.045, 0.095), 0.006, (mats[0] if i % 3 else mats[1],))
        for sd in range(seed + i, seed + 200, 20):
            o = W.board(f'Flake_{i}', *args, sd, cracks=0, cup=0.003, bow=0.002, step=0.03, ragged=0.8)
            dirs = [(o.data.loops[q].vertex_index, o.data.loops[p.loop_start + (q - p.loop_start + 1) % p.loop_total].vertex_index) for p in o.data.polygons for q in p.loop_indices]
            if len(set(dirs)) == len(dirs):
                break
            bpy.data.objects.remove(o, do_unlink=True)   # a sliver whose outline folded over
        W.xform(o, Matrix.Translation((x + rnd.uniform(-0.03, 0.03), y, 0.1)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z'))
        drop(o)
        W.settle(o, near, direction=(0, 1, 0), floor=False, reach_m=reach)
        near.append(W.tree(o)); out.append(o)
    return out


def side_tie(name, sx, z, px, pr, posts, mats, seed, rope, y0, y1, rise=0.02, rt=0.021):
    """A thin pole outside the front and back post of one side, lashed to both."""
    tx = sx * (px + pr + rt + 0.03)
    o = W.pole(name, [(tx, y0, z - rise / 2), (tx + sx * 0.003, 0.0, z), (tx, y1, z + rise / 2)], rt, rt * 0.86, mats, seed, sides=12, seg=0.075, amp=0.0014, age=0.8)
    tr = [W.tree(posts[sx, -1]), W.tree(posts[sx, 1])]
    W.settle(o, tr, direction=(-sx, 0, 0), floor=False, reach_m=0.09)
    out, tt = [o], W.tree(o)
    for sy, t in ((-1, tr[0]), (1, tr[1])):
        yp = centre(posts[sx, sy], 2, z).y
        rc = centre(o, 1, yp)
        pc = centre(posts[sx, sy], 2, rc.z)
        out += K.square(f'Lash_{name}_{sy:+d}', pc, (0, 0, 1), pr, rc, (0, 1, 0), rt, [t, tt], turns=3, r=ROPE, seed=seed + 5 + sy, mat=rope).out
    return out


def report(tag, body, detail, facts, logs):
    for k, obs in (('body', body), ('all', body + detail)):
        co = np.array([v.co for o in obs for v in o.data.vertices])
        facts[k] = [np.round(co.min(0), 4).tolist(), np.round(co.max(0), 4).tolist()]
    facts['tris'] = {k: sum(C.tri_count(o) for o in obs) for k, obs in (('logs', logs), ('body', body), ('detail', detail))}
    facts['high'] = sorted(((round(max(v.co.z for v in o.data.vertices), 4), o.name) for o in body), reverse=True)[:3]
    print('QP05B_BUILD', tag, json.dumps(facts))


# ------------------------------------------------------------------------------------------------- tile roof
def build_tile():
    """2.4 m wide: a low row of field stones all round, four peeled posts, rafters and battens, small grey tiles."""
    split, bark, end = M.split_mat(), RM.pine_mat(), M.end_mat()
    wood = [(split, bark, end), (split, M.bark_mat(), end)]
    pole, stone, clay, lath_ = RM.pole_mat(), RM.stone_mat(), RM.clay_mat(), M.board_mat('M_QP_Batten', moss=0.0)
    rope = Q.rope_mat()
    PX, PY, PR, BR, RR = 1.055, 0.228, 0.040, 0.036, 0.0205
    SL = math.radians(21.5)
    ts, body, facts = math.tan(SL), [], {}
    EV = 0.312                                                    # the tiles reach from -EV to EV
    rnd = random.Random(2405)

    # stones: the front row and the corners first, two more on each side, a plainer row behind
    st = R.stone_row('Stone_F', (-1.150, -0.226, 0), (1.150, -0.226, 0), 0.178, 0.128, stone, 11, wide=(0.17, 0.33), wet=0.30, stack=(4, 7))
    for sx in (-1, 1):
        st += R.stone_row(f'Stone_S{sx:+d}', (sx * 1.066, -0.134, 0), (sx * 1.066, 0.322, 0), 0.165, 0.127, stone, 15 + sx, wide=(0.17, 0.26), wet=0.30)
    st += R.stone_row('Stone_B', (-0.985, 0.236, 0), (0.985, 0.236, 0), 0.150, 0.127, stone, 19, wide=(0.24, 0.36), wet=0.35, n=5)
    ztop = 0.132                                                  # the highest of them at a known height: the pile is packed for it
    R.settle_row(st, 7, ztop)
    body += st
    stt = [W.tree(o) for o in st]

    # posts, each on its corner stone, a saddle in the top for the beam
    plane = lambda y: 1.466 + ts * (y - 0.345)                          # what the troughs of the tiles lie on    # noqa: E731
    zb = lambda y: plane(y) - (0.013 + RR + RR + BR) / math.cos(SL)      # axis of a beam under rafter and batten  # noqa: E731
    posts = {}
    for i, (sx, sy, bx, by) in enumerate(((-1, -1, 0.008, -0.006), (1, -1, 0.012, 0.007), (-1, 1, 0.010, 0.008), (1, 1, 0.006, -0.010))):
        x, y, z = sx * PX, sy * PY, zb(sy * PY)
        kn = [(rnd.uniform(0.25, 0.45), (math.pi if rnd.random() < 0.5 else 0) + rnd.uniform(-0.5, 0.5), 0.006, 0.016),
              (rnd.uniform(0.55, 0.75), (math.pi if rnd.random() < 0.5 else 0) + rnd.uniform(-0.5, 0.5), 0.005, 0.013)]
        o = W.pole(f'Post_{sx:+d}{sy:+d}', [(x, y, 0.120), (x + sx * bx, y + by, 0.12 + z * 0.33), (x + sx * bx * 0.3, y - by * 0.6, 0.12 + z * 0.62), (x, y, z)],
                   PR * 1.06, PR * 0.93, (pole, end), 700 + 9 * i, sides=18, seg=0.055, amp=0.0022, knots=kn, age=0.6, ends=(None, saddle(y, z, BR)))
        W.settle(o, stt, floor=False, keep=-0.006, reach_m=0.05)
        posts[sx, sy] = o
    body += posts.values()
    pt = {k: W.tree(o) for k, o in posts.items()}

    beams = {}
    for sy, s in ((-1, 31), (1, 32)):
        y, z = sy * PY, zb(sy * PY) + 0.014
        o = W.pole(f'Beam_{sy:+d}', [(-1.155, y + 0.003, z + 0.001), (-PX, y, z), (-0.4, y + 0.006 * sy, z - 0.003), (0.4, y - 0.005, z - 0.002), (PX, y, z), (1.155, y - 0.004, z + 0.002)],
                   BR, BR * 0.95, (pole, end), s, sides=16, seg=0.075, amp=0.0016, age=0.6, calm=[(0.045, 0.05), (0.955, 0.05)])
        W.settle(o, [pt[-1, sy], pt[1, sy]], floor=False, reach_m=0.05)
        beams[sy] = o
    body += beams.values()
    bt = [W.tree(o) for o in beams.values()]

    # round rafters, their ends free at the eave
    raf, n = [], 10
    for i in range(n):
        x = -1.085 + 2.17 * i / (n - 1) + rnd.uniform(-0.012, 0.012)
        a, b = 0.018 - EV + rnd.uniform(-0.010, 0.006), EV - 0.014 + rnd.uniform(-0.006, 0.006)
        zr = lambda y: plane(y) - (0.013 + RR) / math.cos(SL) + 0.010   # noqa: E731
        r = RR * rnd.uniform(0.94, 1.06)
        o = W.pole(f'Rafter_{i}', [(x, a, zr(a)), (x + rnd.uniform(-0.006, 0.006), 0.0, zr(0.0)), (x + rnd.uniform(-0.01, 0.01), b, zr(b))], r, r * 0.94, (pole, end), 740 + i, sides=11, seg=0.085, amp=0.0012, age=0.65)
        R.rest(o, bt)
        raf.append(o)
    body += raf
    rt = [W.tree(o) for o in raf]

    # thin boards side by side over the rafters, so no sky shows between the tiles; the strip at the eave is thicker, it props the first row
    bat, k = [], 7
    wide = (2 * EV / math.cos(SL) - 0.052) / k
    for i in range(k + 1):
        s = (0.022 if i == 0 else 0.042 + wide * (i - 0.5)) * math.cos(SL)
        y, t = -EV + s, 0.026 if i == 0 else 0.012
        o = W.board(f'Batten_{i}', wide - 0.0015 if i else 0.034, 2.262 + rnd.uniform(-0.02, 0.02), t, (lath_,), 760 + i, cracks=0, cup=0.0, bow=0.0, step=0.20, ragged=0.35, waney=0.25, age=0.5)
        W.xform(o, Matrix.Translation((rnd.uniform(-0.01, 0.01), y, plane(y) + 0.03)) @ Matrix.Rotation(SL, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'Z'))
        R.rest(o, rt, tilt=1)
        bat.append(o)
    body += bat

    # tiles: all one size; four have slipped, two are broken at the eave
    z0 = max(v.co.z - ts * (v.co.y + EV) for o in bat[1:] for v in o.data.vertices)
    slip = {(1, 3, 3): (0.040, -0.10), (1, 8, 5): (0.056, 0.15), (1, 8, 4): (0.018, 0.05), (0, 8, 5): (0.018, 0.0), (1, 10, 1): (0.024, -0.06), (0, 5, 2): (0.020, 0.0)}
    tiles, rows = R.tile_roof('Tiles', -EV, EV, z0 - 0.0012, SL, clay, 2411, pans=12, slipped=slip, broken={(1, 4, 0): (1, 0.34), (1, 11, 0): (-1, 0.22), (0, 7, 0): (1, 0.30)})
    body.append(tiles)
    ridge, nr = R.ridge_row('Ridge', -1.182, 1.196, EV - 0.023, SL * 0.62, clay, 2433, [W.tree(tiles)])
    for sink in (0.0040, 0.0046, 0.0052, 0.0035, 0.0058):
        clayb = R.bedding('Bedding', -1.160, 1.160, EV - 0.071, EV + 0.027, W.tree(tiles), W.tree(ridge), lambda y: z0 + ts * (min(y, EV + 0.005) + EV) + 0.004, RM.mortar_mat(), 5, sink=sink)
        if not R.coplanar([tiles, ridge, clayb]):
            break
        R.drop_objects([clayb])
    else:
        raise RuntimeError('bedding lies in the plane of a tile')
    body += [ridge, clayb]
    facts['tiles'] = {'rows': rows, 'troughs': 12 * rows, 'covers': 13 * rows, 'ridge': nr}

    body += side_tie('Tie_L', -1, 0.86, PX, PR, posts, (pole, end), 50, rope, -0.300, 0.322)
    body += side_tie('Tie_R', 1, 0.90, PX, PR, posts, (pole, end), 60, rope, -0.310, 0.318)

    # the wood: a third of it whole round logs, thick and thin
    pile = R.Pile('Log_T', wood, rnd, stt, posts=[((-9, -PX + PR + 0.02, t) if sx < 0 else (PX - PR - 0.02, 9, t)) for (sx, sy), t in pt.items()] + [(-9, 9, bt[0])], length=(0.520, 0.580))
    pool = ['stick'] * 3 + ['round_small'] * 3 + ['third'] * 2 + ['lump'] * 2 + ['quarter_fat', 'wedge', 'heartless']
    quota = {'round_big': 9, 'round_mid': 12, 'round_small': 13, 'stick': 9, 'chunk': 13, 'lump': 13, 'cheek': 8, 'third': 10, 'quarter_fat': 6, 'half': 4, 'wedge': 3}

    def top(x):
        return 1.126 + 0.008 * W.n3(x * 2.3 + 4, 0.5, 3)
    pile.fill(-1.004, 1.004, ztop + 0.001, top, pool, 81, quota=quota, edge=0.60, barkup=0.02, walls=True)
    pile.close()
    pile.stop_gaps(-1.004, 1.004, ztop - 0.01, 1.13, support=stt, most=640)
    body += pile.logs + pile.sticks
    facts.update(pile.facts())

    near = stt + list(pt.values())
    lately = dry()
    detail = fallen((('half', -0.58, 1.18, 90, 0.46, 811, 0.2), ('round_small', 0.62, -1.30, 20, 0.42, 812, 0.6), ('wedge', 0.40, 0.35, 118, 0.32, 813, 0.1)), lately, near, y=-0.66)
    detail += flakes((-0.85, -0.40, -0.28, 0.18, 0.50, 0.80, 0.95), lately, near, 820, y=-0.76)
    R.shake_apart([o for o in body if o.name.startswith('Lash')], 5, (0.0003, 0.0003, 0.0003), 0.002)
    report('tile', body, detail, facts, pile.logs)
    return body, detail, facts


# ------------------------------------------------------------------------------------------------- half empty
def cross_tie(name, at, n, a, b, solids, rope, seed, half=0.024, deep=0.040, turns=1, r=ROPE * 0.80):
    """Two strips that cross on a roof, sewn down: the cord comes up through the bark, goes over the crossing on both
    diagonals and down again. at: on top of the upper strip; n: roof normal; a, b: directions of the strips."""
    at, n = Vector(at), Vector(n).normalized()
    d1, d2 = (Vector(a) + Vector(b)).normalized(), (Vector(a) - Vector(b)).normalized()
    L = K.Lash(name, solids, r, seed, rope)
    for i, (d, k) in enumerate((d, k) for k in range(turns) for d in (d1, d2)):
        side = n.cross(d) * (2.1 * L.r * (k - (turns - 1) / 2))
        P = [at + side + d * (half * 1.25 * s) - n * (deep * abs(s) ** 3) for s in np.linspace(-1, 1, 15)]
        T = K.tighten([tuple(p) for p in P], L.wood, L.cords, L.r, n=22, rounds=40, closed=False)
        o = K.cord(f'{name}_X{i}', [Vector(p) for p in T], L.r, sides=6, mat=rope, twist_seed=seed + i)
        L.out.append(o); L.cords.append(K.tree(o))
    k0 = len(L.out)
    for h in (2.4, 2.65, 2.9, 2.2, 3.1):                           # the knot sits on the cords, no face of it in the plane of one of theirs
        L.knot(at + n * L.r * h, n, down=-d1, tail=(0.016, 0.026))
        if not R.coplanar(L.out):
            break
        R.drop_objects(L.out[k0:]); del L.out[k0:]
    else:
        L.knot(at + n * L.r * 2.4, n, down=-d1, tail=(0.016, 0.026))
    return L.out


def build_half():
    """1.9 m wide: bark-on posts, a roof of bark shingles under split bamboo, the pile high at the left post, the right
    third used up."""
    split, bark, end = M.split_mat(), RM.pine_mat(), M.end_mat()
    wood = [(split, bark, end), (split, M.bark_mat(), end)]
    pbark, peel, sheet = M.bark_mat('M_QP_PostBark', tile=0.50, moss=0.30, light=1.45), M.peeled_mat(), RM.sheet_mat(kind='fir', wet=0.5)
    rope = Q.rope_mat()
    PX, PY, PR, BR, RR = 0.790, 0.245, 0.042, 0.037, 0.0165
    SL = math.radians(20.0)
    ts, body, facts = math.tan(SL), [], {}
    rnd = random.Random(1905)

    # ground poles between the posts, bare where the wood is gone
    gp = []
    for i, (y, r) in enumerate(((-0.222, 0.056), (0.205, 0.052))):
        o = W.pole(f'Sleeper_{i}', [(-0.742 + 0.004 * i, y, r), (-0.25, y + 0.005, r), (0.30, y - 0.005, r), (0.742, y, r)], r, r * 0.93, (pbark, end), 840 + i, sides=16, seg=0.075, amp=0.0036, age=0.9,
                   knots=[(0.72, 2.2, 0.007, 0.018)])
        gp.append(drop(o))
    body += gp
    gt = [W.tree(o) for o in gp]

    plane = lambda y: 1.372 + ts * (y - 0.345)      # upper side of the battens              # noqa: E731
    zb = lambda y: plane(y) - (0.012 + 2 * RR + BR) / math.cos(SL)   # beam axis            # noqa: E731
    posts = {}
    for i, (sx, sy, bx, by) in enumerate(((-1, -1, 0.004, -0.010), (1, -1, 0.012, -0.004), (-1, 1, 0.006, 0.008), (1, 1, 0.014, 0.006))):
        x, y, z = sx * PX, sy * PY, zb(sy * PY)
        kn = [(rnd.uniform(0.22, 0.42), (math.pi if rnd.random() < 0.5 else 0) + rnd.uniform(-0.5, 0.5), 0.008, 0.017),
              (rnd.uniform(0.52, 0.70), (math.pi if rnd.random() < 0.5 else 0) + rnd.uniform(-0.5, 0.5), 0.006, 0.014)]
        o = W.pole(f'Post_{sx:+d}{sy:+d}', [(x, y, 0), (x + sx * bx, y + by, z * 0.36), (x + sx * bx * 0.4, y - by * 0.5, z * 0.70), (x, y, z)], PR * 1.06, PR * 0.95, (pbark, end), 850 + 7 * i,
                   sides=19, seg=0.050, amp=0.0042, knots=kn, age=0.7, ends=(None, saddle(y, z, BR)))
        posts[sx, sy] = drop(o)
    body += posts.values()
    pt = {k: W.tree(o) for k, o in posts.items()}
    beams = {}
    for sy, s in ((-1, 41), (1, 42)):
        y, z = sy * PY, zb(sy * PY) + 0.014
        o = W.pole(f'Beam_{sy:+d}', [(-0.905, y + 0.003, z + 0.002), (-PX, y, z), (-0.3, y + 0.007 * sy, z + 0.002), (0.3, y - 0.006, z - 0.002), (PX, y, z), (0.905, y - 0.004, z - 0.002)],
                   BR, BR * 0.94, (pbark, end), s, sides=17, seg=0.060, amp=0.0030, age=0.7, calm=[(0.064, 0.05), (0.936, 0.05)], knots=[(0.6 if sy < 0 else 0.35, 4.2, 0.006, 0.014)])
        W.settle(o, [pt[-1, sy], pt[1, sy]], floor=False, reach_m=0.05)
        beams[sy] = o
    body += beams.values()
    bt = {sy: W.tree(o) for sy, o in beams.items()}
    # beams tied down to the posts: over the beam, slanting across the post, under a peg
    cords = {}
    for (sx, sy), o in posts.items():
        zc = centre(beams[sy], 0, sx * PX).z
        y, zp = sy * PY, zc - 0.108
        peg = W.pole(f'Peg_{sx:+d}{sy:+d}', [(sx * (PX - 0.076), y, zp + 0.002), (sx * (PX + 0.066), y, zp - 0.002)], 0.0105, 0.0098, (peel, end), 60 + sx + 3 * sy, sides=9, seg=0.05, amp=0.001, age=0.5)
        L = K.over_peg(f'Strap_{sx:+d}{sy:+d}', (sx * (PX + 0.052), y, zc), (sx, 0, 0), BR, PR, (sx * (PX - 0.052), y, zp), 0.0100, (0, 0, 1), (0, sy, 0), [pt[sx, sy], bt[sy], W.tree(peg)],
                       turns=2, r=ROPE, seed=70 + 5 * sx + 9 * sy, mat=rope)
        body += [peg] + L.out
        cords[sx, sy] = L.cords

    # the low rail behind
    zr = 0.462
    rail = W.pole('Rail', [(-0.872, 0.36, zr + 0.006), (-0.3, 0.364, zr), (0.3, 0.359, zr - 0.004), (0.876, 0.36, zr + 0.002)], 0.0225, 0.0190, (peel, end), 77, sides=13, seg=0.085, amp=0.0014, age=0.8)
    W.settle(rail, [pt[-1, 1], pt[1, 1]], direction=(0, -1, 0), floor=False, reach_m=0.10)
    body.append(rail)
    for sx in (-1, 1):
        rc = centre(rail, 0, centre(posts[sx, 1], 2, zr).x)
        pc = centre(posts[sx, 1], 2, rc.z)
        body += K.square(f'Lash_Rail{sx:+d}', pc, (0, 0, 1), PR, rc, (1, 0, 0), 0.0208, [pt[sx, 1], W.tree(rail)], turns=3, r=ROPE, seed=91 + sx, mat=rope).out

    # rafters and battens
    raf = []
    for i in range(5):
        x = -0.800 + 0.400 * i + rnd.uniform(-0.015, 0.015) + (0.075 if i == 0 else -0.075 if i == 4 else 0)
        zz = lambda y: plane(y) - (0.012 + RR) / math.cos(SL) + 0.012   # noqa: E731
        r = RR * rnd.uniform(0.93, 1.05)
        o = W.pole(f'Rafter_{i}', [(x, -0.312, zz(-0.312)), (x + rnd.uniform(-0.008, 0.008), 0, zz(0)), (x + rnd.uniform(-0.01, 0.01), 0.316, zz(0.316))], r, r * 0.92, (pbark, end), 860 + i, sides=11, seg=0.085, amp=0.0022, age=0.7)
        R.rest(o, list(bt.values()) + [c for v in cords.values() for c in v])
        raf.append(o)
    body += raf
    rt = [W.tree(o) for o in raf]
    bat = []
    for i, y in enumerate((-0.288, -0.130, 0.033, 0.200, 0.300)):
        o = W.board(f'Batten_{i}', 0.040, 1.800 + rnd.uniform(-0.02, 0.02), 0.012, (M.board_mat('M_QP_Batten', moss=0.0),), 870 + i, cracks=0, cup=0.0, bow=0.0, step=0.20, ragged=0.35, age=0.5)
        W.xform(o, Matrix.Translation((rnd.uniform(-0.01, 0.01), y, plane(y) + 0.03)) @ Matrix.Rotation(SL, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'Z'))
        R.rest(o, rt, tilt=1)
        bat.append(o)
    body += bat

    # three courses of bark sheets from the eave up, every other sheet over the edges of its neighbours
    on, sheets = [W.tree(o) for o in bat], []
    for c, (y, num, off) in enumerate(((-0.162, 8, 0.0), (0.004, 7, 0.06), (0.152, 8, -0.03))):
        wd = 1.86 / num
        below = list(on)
        first = []
        for i in [j for j in range(num) if j % 2 == 0] + [j for j in range(num) if j % 2]:
            x = -0.93 + wd * (i + 0.5) + off * (0.5 if 0 < i < num - 1 else 0) + rnd.uniform(-0.010, 0.010)
            w, ln = wd * (1.03 if i % 2 == 0 else 1.24) + rnd.uniform(-0.010, 0.010), rnd.uniform(0.352, 0.384) - (0.02 if c == 2 else 0)
            o = W.board(f'Sheet_{c}{i}', w, ln, rnd.uniform(0.0085, 0.0115), (sheet,), 900 + 20 * c + i, cracks=rnd.choice((4, 5, 6)), cup=rnd.uniform(-0.004, 0.0) if i % 2 else rnd.uniform(-0.001, 0.002),
                        bow=rnd.uniform(-0.002, 0.003), twist=rnd.uniform(-0.002, 0.002), wear=2.4, ragged=1.6, waney=2.2, age=0.8, step=0.040,
                        bite={(0, 2): (1, -1, 0.07, 0.06), (0, 5): (-1, -1, 0.09, 0.05), (1, 4): (1, -1, 0.06, 0.08), (2, 1): (-1, -1, 0.06, 0.05)}.get((c, i)))
            W.xform(o, Matrix.Translation((x, y + rnd.uniform(-0.010, 0.010), plane(y) + 0.08)) @ Matrix.Rotation(SL, 4, 'X') @ Matrix.Rotation(rnd.uniform(-0.05, 0.05), 4, 'Z'))
            R.rest(o, below + (first if i % 2 else []))
            R.droop(o, below + (first if i % 2 else []), (0, -math.sin(SL), math.cos(SL)))
            t = W.tree(o)
            (first if i % 2 == 0 else on).append(t)
            sheets.append(o)
        on += first
    R.shake_apart(bat + sheets, 9, (0.0006, 0.0006, 0.0004), 0.0015)
    body += sheets
    up = Vector((0, -math.sin(SL), math.cos(SL)))
    tops = [W.tree(o) for o in sheets]

    # split bamboo over the courses: three along the eave, four down the slope under them, sewn down where they cross
    strips = []

    def strip(name, axis, across, a, b, knots, r, seed, on_, width=0.024):
        kx, kz = R.low_line(on_, axis, across, a, b, r, knots, stiff=0.45)
        P = [Vector((x, across, z)) if axis == 'x' else Vector((across, x, z)) for x, z in zip(kx, kz)]
        o = Q.lath(name, 'old', P[0], P[-1], width=width, thick=0.0075, cane=seed % 3, face=tuple(up), seed=seed)
        a0, d = P[0], (P[-1] - P[0])
        s_ = np.array([(p - a0).dot(d) / d.length_squared for p in P])
        off = [(p - a0 - d * t) for p, t in zip(P, s_)]
        for v in o.data.vertices:   # bend the straight strip onto the line that lies on the roof
            t = min(1.0, max(0.0, (v.co - a0).dot(d) / d.length_squared))
            v.co += Vector([float(np.interp(t, s_, [q[k] for q in off])) for k in range(3)])
        o.data.update()
        W.settle(o, on_, floor=False, reach_m=0.05, back_m=0.05)
        strips.append(o)
        return o
    down = [strip(f'Strip_D{i}', 'y', x, -0.262, 0.300, np.linspace(-0.262, 0.300, 15), 0.0055, 20 + i, tops, width=0.021) for i, x in enumerate((-0.700, -0.245, 0.235, 0.705))]
    dt = [W.tree(o) for o in down]
    along = [strip(f'Strip_A{i}', 'x', y, -0.925, 0.925, np.linspace(-0.925, 0.925, 41), 0.0055, 30 + i, tops + dt) for i, y in enumerate((-0.185, 0.030, 0.232))]
    body += strips
    at_ = [W.tree(o) for o in along]
    for i, a in enumerate(along):
        for j, d in enumerate(down):
            x = centre(d, 1, (-0.185, 0.030, 0.232)[i], 0.06).x
            hit = at_[i].ray_cast(Vector((x, (-0.185, 0.030, 0.232)[i], 3)), Vector((0, 0, -1)), 4)[0]
            if hit is None:
                raise RuntimeError(f'strip {i} misses crossing {j}')
            body += cross_tie(f'Lash_X{i}{j}', hit, up, (1, 0, 0), (0, math.cos(SL), math.sin(SL)), [at_[i], dt[j]], rope, 300 + 10 * i + j)

    # the pile: against the left posts, stepping down to the right
    pile = R.Pile('Log_H', wood, rnd, gt, posts=[((-9, -PX + PR + 0.02, t) if sx < 0 else (PX - PR - 0.02, 9, t)) for (sx, sy), t in pt.items()], length=(0.500, 0.565), age=(0.38, 0.22))
    pool = ['round_small'] * 2 + ['stick'] + ['third'] * 3 + ['lump'] * 3 + ['quarter_fat'] * 3 + ['wedge'] * 2
    quota = {'quarter_fat': 9, 'third': 9, 'chunk': 8, 'half': 5, 'cheek': 3, 'lump': 4, 'wedge': 3, 'round_small': 3, 'round_mid': 1, 'stick': 1}

    def top(x):
        s = [(-0.76, 0.985), (-0.52, 0.955), (-0.30, 0.82), (-0.11, 0.67), (0.06, 0.52), (0.20, 0.40), (0.34, 0.28), (0.40, 0.115), (0.9, 0.10)]
        return float(np.interp(x, [a for a, _ in s], [b for _, b in s]))
    z0 = max(max(v.co.z for v in o.data.vertices) for o in gp)
    pile.fill(-0.746, 0.420, z0 + 0.001, top, pool, 63, quota=quota, edge=0.40, barkup=0.085, walls=(True, False))
    pile.close()
    pile.stop_gaps(-0.746, 0.42, z0 - 0.004, 1.0, support=gt, most=560)
    body += pile.logs + pile.sticks
    facts.update(pile.facts())

    # what is left on the bare poles, and what fell in front
    lt = [W.tree(o) for o in pile.logs]
    left = []
    for i, (kind, x, yaw, sd, ln) in enumerate((('stick', 0.505, 0.13, 871, 0.50), ('round_small', 0.650, -0.07, 872, 0.53))):
        poly, r = W.section(kind, random.Random(sd))
        o = W.log(f'Log_Left{i}', poly, r, ln, wood[i], sd, age=0.4 + 0.3 * i)
        W.xform(o, Matrix.Translation((x, 0.0, 0.30)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.radians(170 if kind == 'half' else 40), 4, 'Y'))
        W.settle(o, gt + lt, floor=False, reach_m=0.4)
        lt.append(W.tree(o)); left.append(o)
    body += left
    near = gt + list(pt.values()) + [W.tree(o) for o in pile.logs if low(o) < 0.3]
    lately = dry()
    detail = fallen((('round_small', 0.33, 1.20, 30, 0.42, 881, 0.5), ('stick', 0.05, 0.62, 20, 0.30, 882, 0.35)), lately, near)
    detail += flakes((-0.35, -0.12, 0.02, 0.09, 0.15, 0.22, 0.28, 0.36, 0.42, 0.47, 0.52, 0.58, 0.66, 0.72, 0.78), lately, near, 890)
    # twigs for lighting the stove, leaning on the outside of the left front post
    pc = centre(posts[-1, -1], 2, 0.80)
    tw = R.twig_bundle('Twig', (pc.x - 0.160, pc.y - 0.012, 0.0), (pc.x - PR - 0.050, pc.y + 0.010, 0.86), 30, (RM.twig_mat(), end), 990, rad=0.043, rope=rope, ties=(0.36, 0.44))
    step = 0.0
    co = [[v.co.copy() for v in o.data.vertices] for o in tw]
    while step < 0.08:      # pushed against the post until the first twig touches
        hit = any(W.tree(o).overlap(pt[-1, -1]) for o in tw)
        if hit:
            break
        step += 0.002
        for o, c in zip(tw, co):
            for v, p in zip(o.data.vertices, c):
                v.co = p + Vector((step, 0, 0))
            o.data.update()
    facts['twigs_moved_mm'] = round(step * 1000, 1)
    body += tw
    report('half', body, detail, facts, pile.logs)
    return body, detail, facts


# ------------------------------------------------------------------------------------------------- lean-to
def turned(o):
    """BVH tree of o in the frame of a pile whose logs run along the wall (pile x = world y, pile y = -world x)."""
    me = o.data
    return BVHTree.FromPolygons([Vector((v.co.y, -v.co.x, v.co.z)) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], epsilon=0.0)


def build_lean():
    """1.6 m wide, back to the wall: two forked trunks in front carry a beam across their four arms, two taller posts stand
    behind, bark-on poles side by side run down the slope under long sheets of bark; the logs lie along the wall."""
    split, bark, end = M.split_mat('M_QP_WoodSplitTorn', torn=1.0), RM.pine_mat(), M.end_mat()
    wood = (split, bark, end)
    pbark, thin, sheet = M.bark_mat('M_QP_PostBark', tile=0.50, moss=0.30, light=1.45), M.bark_mat('M_QP_RoofPole', tile=0.34, moss=0.10, light=1.55), RM.sheet_mat('M_QP_BarkSheetPine', kind='pine', wet=0.35)
    rope = Q.rope_mat()
    PX, YF, YB, PF, PB, BR, RR = 0.632, -0.246, 0.258, 0.060, 0.044, 0.040, 0.0285
    SL = math.radians(25.0)
    ts, body, facts = math.tan(SL), [], {}
    rnd = random.Random(1605)
    plane = lambda y: 1.452 + ts * (y - 0.375)      # upper side of the poles            # noqa: E731
    zb = lambda y: plane(y) - (2 * RR + BR) / math.cos(SL)                               # noqa: E731

    # front: trunks that divide; both arms of each are hollowed for the beam that lies across them
    zf, trunks = zb(YF), {}
    for sx, sd, ln in ((-1, 510, (-0.010, 0.006)), (1, 523, (0.014, -0.004))):
        trunks[sx] = R.fork(f'Fork_{sx:+d}', sx * PX, YF, zf - 0.185, PF, (pbark, end), sd, across=(-sx, 0, 0), spread=0.108 if sx < 0 else 0.100, reach=0.185, low=0.13, lean=ln, cut=saddle(YF, zf, BR))
        body += trunks[sx]
    ft = {k: [W.tree(o) for o in v] for k, v in trunks.items()}
    posts = {}
    for i, (sx, bx, by) in enumerate(((-1, 0.012, 0.006), (1, -0.008, 0.010))):
        x, z = sx * (PX + 0.018), zb(YB)
        o = W.pole(f'Post_{sx:+d}', [(x + sx * 0.006, YB, 0), (x + bx, YB + by, z * 0.34), (x - bx * 0.6, YB - by * 0.3, z * 0.68), (x, YB, z)], PB * 1.06, PB * 0.92, (pbark, end), 540 + 7 * i, sides=18, seg=0.055, amp=0.0040,
                   knots=[(0.31 + 0.2 * i, 4.4 - i, 0.008, 0.017), (0.72 - 0.1 * i, 1.0 + i, 0.006, 0.014)], age=0.7, ends=(None, saddle(YB, z, BR)))
        posts[sx] = drop(o)
    body += posts.values()
    pt = {k: W.tree(o) for k, o in posts.items()}

    beams = []
    for y, s, on in ((YF, 51, ft[-1] + ft[1]), (YB, 52, list(pt.values()))):
        z = zb(y) + 0.014
        o = W.pole(f'Beam_{len(beams)}', [(-0.792, y + 0.002, z + 0.001), (-PX, y, z), (-0.2, y + 0.003, z), (0.2, y - 0.003, z), (PX, y, z), (0.790, y - 0.003, z + 0.001)], BR, BR * 0.96, (pbark, end), s, sides=17, seg=0.065, amp=0.0024, age=0.7,
                   calm=[(0.10, 0.13), (0.90, 0.13)])
        W.settle(o, on, floor=False, reach_m=0.05)
        beams.append(o)
    body += beams
    bt = [W.tree(o) for o in beams]
    for o in posts.values():                                       # the beam lies firmly on one post; the other is let grow to it
        for _ in range(24):
            if W.tree(o).overlap(bt[1]):
                break
            top = max(v.co.z for v in o.data.vertices)
            for v in o.data.vertices:
                v.co.z *= 1 + 0.0005 / top
            o.data.update()
        else:
            raise RuntimeError(f'{o.name} does not reach its beam')

    # the roof: round poles side by side, each pushed up to the one before, their ends uneven at the eave
    poles, x, prev = [], -0.772, None
    while x < 0.768:
        i, r = len(poles), RR * rnd.uniform(0.86, 1.08)
        a, b = -0.324 + rnd.uniform(-0.013, 0.026), 0.326 + rnd.uniform(-0.016, 0.008)
        zr = lambda y: plane(y) - RR / math.cos(SL) + 0.012   # noqa: E731
        cx, cz = rnd.uniform(-0.0035, 0.0035), rnd.uniform(-0.002, 0.002)
        x0 = x if prev is None else x + 0.034
        ax = [(x0, a, zr(a)), (x0 + cx, -0.12, zr(-0.12) + cz), (x0 - cx * 0.6, 0.13, zr(0.13) - cz), (x0, b, zr(b))]
        o = W.pole(f'RoofPole_{i}', ax[::-1] if i % 2 else ax, r, r * rnd.uniform(0.90, 0.97), (thin, end), 560 + 3 * i, sides=12, seg=0.075, amp=0.0014, age=rnd.uniform(0.45, 0.85),
                   knots=[(rnd.uniform(0.2, 0.8), rnd.uniform(0, 6.28), 0.004, 0.010)] if i % 3 == 0 else ())
        R.rest(o, bt, tilt=1)
        if prev is not None:
            co = [v.co.copy() for v in o.data.vertices]
            c, best = sum(co, Vector()) / len(co), None
            for yaw in (0.0, -0.024, -0.012, 0.012, 0.024):   # turned a little until it lies against its neighbour along its length
                for v, q in zip(o.data.vertices, co):
                    v.co = q
                W.xform(o, Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation(-c))
                W.settle(o, [prev], direction=(-1, 0, 0), floor=False, reach_m=0.08, back_m=0.05)
                q = [v.co.copy() for v in o.data.vertices]
                m = sum(v.x for v in q) / len(q)
                if best is None or m < best[0] - 0.0005:
                    best = (m, q)
            for v, q in zip(o.data.vertices, best[1]):
                v.co = q
            o.data.update()
        prev = W.tree(o)
        co = np.array([v.co.x for v in o.data.vertices])
        x = float((co.min() + co.max()) / 2) + r
        poles.append(o)
    off = -(min(v.co.x for v in poles[0].data.vertices) + max(v.co.x for v in poles[-1].data.vertices)) / 2
    for o in poles:
        W.xform(o, Matrix.Translation((off, 0, 0)))
    body += poles
    rt = [W.tree(o) for o in poles]
    facts['roof_poles'], facts['roof_shifted_mm'] = len(poles), round(off * 1000, 1)

    # long sheets of bark, every other one over the edges of its neighbours
    on, sheets, num, wide = list(rt), [], 7, 1.60
    laid = {}
    for i in (0, 2, 4, 6, 1, 3, 5):
        wd = wide / num
        w, ln = wd * (0.96 if i % 2 == 0 else 1.22) + rnd.uniform(-0.015, 0.015), rnd.uniform(0.665, 0.697)
        x, y = -wide / 2 + wd * (i + 0.5) + rnd.uniform(-0.010, 0.010), -0.008 + rnd.uniform(-0.006, 0.006)
        o = W.board(f'Sheet_{i}', w, ln, rnd.uniform(0.0075, 0.0100), (sheet,), 600 + 9 * i, cracks=rnd.choice((2, 3, 3)), cup=rnd.uniform(-0.004, 0.000) if i % 2 else rnd.uniform(-0.001, 0.003), bow=rnd.uniform(-0.002, 0.002),
                    twist=rnd.uniform(-0.002, 0.002), wear=1.7, ragged=3.4, waney=5.0, age=0.8, step=0.036, bite={1: (1, -1, 0.07, 0.10), 4: (-1, -1, 0.06, 0.13), 5: (1, -1, 0.05, 0.08)}.get(i))
        W.xform(o, Matrix.Translation((x, y, plane(y) + 0.07)) @ Matrix.Rotation(SL, 4, 'X') @ Matrix.Rotation(rnd.uniform(-0.035, 0.035), 4, 'Z'))
        under = rt + [laid[k] for k in (i - 1, i + 1) if k in laid]
        R.rest(o, under, tilt=1)
        R.droop(o, under, (0, -math.sin(SL), math.cos(SL)))
        laid[i] = W.tree(o); sheets.append(o)
    on += list(laid.values())
    body += sheets

    # two crooked poles over the bark, sewn down through it
    up, sl = Vector((0, -math.sin(SL), math.cos(SL))), (0, math.cos(SL), math.sin(SL))
    for i, (y, r) in enumerate(((-0.182, 0.0200), (0.232, 0.0185))):
        kx, kz = R.low_line(on, 'x', y, -0.800, 0.800, r, np.linspace(-0.800, 0.800, 17), stiff=0.90)
        o = W.pole(f'Press_{i}', [(a, y + 0.012 * W.n3(a * 2.1, 7.0 * i, 3.0), b) for a, b in zip(kx, kz)], r, r * 0.86, (thin, end), 700 + i, sides=11, seg=0.060, amp=0.0012, age=0.6, knots=[(0.37 + 0.2 * i, 1.6, 0.004, 0.010), (0.71 - 0.4 * i, 1.2, 0.004, 0.010)])
        W.settle(o, on, floor=False, reach_m=0.05, back_m=0.05)
        body.append(o)
        t = W.tree(o)
        for j, x in enumerate((-0.615, 0.610)):
            c = centre(o, 0, x + 0.012 * i)
            hit = t.ray_cast(c + up * 0.5, -up, 1.0)[0]
            body += cross_tie(f'Lash_P{i}{j}', hit, up, (1, 0, 0), sl, [t], rope, 720 + 10 * i + j, half=0.044, deep=0.066, turns=2, r=0.0055)

    # two bays of logs along the wall, end to end; the ends meet the posts, the inner ends are uneven
    logs, sticks, lt = [], [], []
    seam = lambda z: 0.034 * W.n3(z * 4.2, 3.3, 8.1) * 1.8                               # where the two bays meet   # noqa: E731
    posts_in = [(-9, YF + PF + 0.03, turned(o)) for v in trunks.values() for o in v] + [(YB - PB - 0.03, 9, turned(o)) for o in posts.values()]
    pool = ['pole_4'] * 3 + ['pole_3'] * 2 + ['pole_flat']
    quota = {'pole_0': 5, 'pole_1': 6, 'pole_2': 7, 'pole_3': 6, 'pole_4': 5, 'pole_half': 3, 'pole_flat': 3}
    piles = []
    for k, (sx, sd) in enumerate(((-1, 162), (1, 44))):
        pile = R.Pile(f'Log_{"LR"[k]}', wood, rnd, (), length=lambda x, z, r_, sx=sx: 0.655 - sx * (seam(z + 0.05) + 0.042 * math.sin(x * 28.0 - 1.0)) - r_.uniform(0.005, 0.014), anchor=(-sx * 0.655, -sx), posts=posts_in, shift=(-0.004, 0.004), age=(0.36, 0.20), crook=0.007, hew=4.5)
        pile.fill(YF + PF + 0.010, YB - PB - 0.008, 0.0005, lambda y: float(np.interp(y, (-0.19, 0.22), (1.000, 1.205))) + 0.012 * k, pool, sd, quota=quota, edge=0.05, walls=True)
        pile.close()
        piles.append(pile)
    for p in piles:
        for o in p.logs:
            W.xform(o, Matrix.Rotation(math.pi / 2, 4, 'Z'))
        logs += p.logs
    body += logs
    facts.update({'logs': len(logs), 'sticks': 0, 'bays': [p.facts() for p in piles]})

    near = [t for v in ft.values() for t in v] + [W.tree(o) for o in logs if low(o) < 0.12]
    lately = dry()
    detail = fallen((('pole_1', -0.20, 1.32, 40, 0.50, 731, 0.45), ('pole_half', 0.36, -1.10, 92, 0.42, 734, 0.15)), lately, near, y=-0.60)
    detail += flakes((-0.52, -0.30, 0.02, 0.10, 0.22, 0.50, 0.72), lately, near, 740, y=-0.70)
    report('lean', body, detail, facts, logs)
    return body, detail, facts


BUILD = {'tile': build_tile, 'lean': build_lean, 'half': build_half}


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] in ('grey', 'model'):
        BUILD[a[1]]()
        if a[0] == 'grey':
            M.grey_all()
        Path(a[2]).resolve().parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(a[2]).resolve()))
    elif a[0] == 'export':
        import build_qp05b_export
        build_qp05b_export.run(a[1], *BUILD[a[1]]())
