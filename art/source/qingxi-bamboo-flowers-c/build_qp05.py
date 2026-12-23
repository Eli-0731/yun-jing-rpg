"""QP05 woodshed, the board-roof one (pack: C-150h-bamboo-wood-flowers.md, batch two; reference art/references/QP05/prompt.txt,
woodshed-three-view-cand-7.png; design views H1-H3, N1).

  B=workspaces/tooling/blender-4.5.3-windows-x64/blender.exe        (from the repo root)
  $B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp05.py -- grey   <out.blend>
  $B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp05.py -- model  <out.blend>   (materials, before the bake)
  $B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp05.py -- twelve <out.png>     (the twelve ways a log is split)
  $B -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp05.py -- export               (bake, LODs, collision, files)

How it stands: four bark-on posts; a long beam lies in a saddle cut in the top of each pair, held down by a rope over the
beam, across the post and under a wooden peg; peeled ties are lashed to the outside of the posts lower down, so beams and
ties never meet at one height. The boards run front to back on the two beams, a lower layer nearly edge to edge and an
upper layer over its joints. A pole above each beam lies on every upper board, its ends drawn down to the beam with rope
(qp_lash.py). No nails.
"""
from pathlib import Path
import json
import math
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qp_bamboo as Q   # noqa: E402
import qp_common as C   # noqa: E402
import qp_lash as K   # noqa: E402
import qp_wood as W   # noqa: E402
import qp_wood_mats as M   # noqa: E402

ASSET = 'QP05_Board_A'
PX, PY = 0.880, 0.270          # post centres
PR = 0.044                     # post radius
BR = 0.037                     # beam radius
ZF, ZB = 1.262, 1.371          # beam axis heights, front and back
SLOPE = math.atan2(ZB - ZF, 2 * PY)
STACK_X = 0.822                # half width of the stack, just inside the posts
POOL = (['half'] * 4 + ['half_big'] * 3 + ['quarter'] * 4 + ['quarter_fat'] * 4 + ['wedge'] * 3 + ['wedge_thin'] * 3 + ['third'] * 4
        + ['heartless'] * 3 + ['slab'] * 2 + ['core'] * 3 + ['round'] * 2 + ['stick'] * 2)
SEED = 86                      # of twelve layouts: many thick pieces, short gaps
THICK = ['half_big'] * 14 + ['half'] * 3 + ['quarter'] * 4 + ['round'] * 3 + ['quarter_fat'] * 2 + ['wedge'] * 2   # the pieces that give the pile its big shapes


def gpu(scene, samples=64):
    """Cycles on the graphics card (OptiX first), the CPU only when there is none."""
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.device = 'CPU'
    ad = bpy.context.preferences.addons.get('cycles')
    if ad is None:
        return 'CPU'
    pr = ad.preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL'):
        try:
            pr.compute_device_type = kind
        except TypeError:
            continue
        pr.get_devices()
        if any(d.type == kind for d in pr.devices):
            for d in pr.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'
            return kind
    return 'CPU'


C.enable_cycles_gpu = gpu   # the shared helper forces the CPU; this build bakes and renders on the GPU


def saddle(yc, zc):
    def f(x, y, z):
        dy = abs(y - yc)
        return min(zc - 0.010, zc - math.sqrt(max(0.0, (BR + 0.001) ** 2 - dy * dy)))
    return f


def build():
    """Everything of the piece in world space. Returns (body objects, detail objects, facts)."""
    split, bark, end = M.split_mat(), M.bark_mat(), M.end_mat()
    pbark, board, peel = M.bark_mat('M_QP_PostBark', tile=0.50, moss=0.45, light=0.92), M.board_mat(), M.peeled_mat()
    rnd = random.Random(5005)
    body, detail, facts = [], [], {}

    # sleepers that keep the stack off the ground
    sl = []
    for i, y in enumerate((-0.165, 0.160)):
        o = W.pole(f'Sleeper_{i}', [(-0.835 + 0.03 * i, y, 0.036), (-0.3, y + 0.006, 0.036), (0.35, y - 0.004, 0.036), (0.825, y, 0.036)], 0.035, 0.032,
                   (pbark, end), 40 + i, sides=12, seg=0.09, amp=0.002, age=0.9, calm=[(0.5, 9.0)])
        W.xform(o, Matrix.Translation((0, 0, -min(v.co.z for v in o.data.vertices))))
        sl.append(o)
    body += sl

    # posts: bark on, slightly crooked (never towards the stack), knots, a saddle in the top
    posts, bend = {}, {(-1, -1): (0.010, -0.010), (1, -1): (0.004, 0.012), (-1, 1): (0.006, 0.010), (1, 1): (0.012, -0.008)}
    for (sx, sy), (bx, by) in bend.items():
        x, y, zc = sx * PX, sy * PY, (ZF if sy < 0 else ZB)
        k = rnd.randrange(999)
        kn = [(rnd.uniform(0.22, 0.42), rnd.uniform(0, 6.28), 0.008, 0.017), (rnd.uniform(0.52, 0.68), rnd.uniform(0, 6.28), 0.006, 0.014)]
        # keep the knots off the side the stack leans on: angle 0 is along ref x tangent = +y for a vertical pole
        kn = [(t, (math.pi if a > math.pi else 0) + rnd.uniform(-0.5, 0.5), h, s) for t, a, h, s in kn]
        o = W.pole(f'Post_{sx:+d}{sy:+d}', [(x, y, 0), (x + sx * bx, y + by, zc * 0.38), (x + sx * bx * 0.4, y - by * 0.5, zc * 0.72), (x, y, zc)],
                   PR * rnd.uniform(1.0, 1.06), PR * rnd.uniform(0.92, 0.98), (pbark, end), 100 + k, sides=20, seg=0.046, amp=0.0042, knots=kn, age=0.7,
                   ends=(None, saddle(y, zc)))
        W.xform(o, Matrix.Translation((0, 0, -min(v.co.z for v in o.data.vertices))))
        posts[sx, sy] = o
    body += posts.values()
    ptree = {k: W.tree(o) for k, o in posts.items()}

    # long beams in the saddles
    beams = {}
    for sy, zc, s in ((-1, ZF, 11), (1, ZB, 12)):
        y = sy * PY
        o = W.pole(f'Beam_{sy:+d}', [(-1.012, y + 0.004, zc + 0.002), (-PX, y, zc), (-0.30, y + 0.010 * sy, zc + 0.003), (0.35, y - 0.007, zc - 0.002), (PX, y, zc), (1.012, y - 0.005, zc - 0.003)],
                   BR, BR * 0.95, (pbark, end), s, sides=18, seg=0.055, amp=0.0030, age=0.7, knots=[(0.33 if sy < 0 else 0.62, 4.0, 0.006, 0.014)],
                   calm=[(0.06, 0.05), (0.94, 0.05)])
        W.xform(o, Matrix.Translation((0, 0, 0.012)))
        dz = 0.012 - W.settle(o, [ptree[-1, sy], ptree[1, sy]], floor=False, reach_m=0.05)
        beams[sy] = (o, zc + dz)
    body += [b for b, _ in beams.values()]
    btree = [W.tree(b) for b, _ in beams.values()]

    # pegs through the posts; a rope over the beam's end, slanting across the post and under the peg's inner end
    rr, rope = 0.0046, Q.rope_mat()
    beam_of = {sy: W.tree(b) for sy, (b, _) in beams.items()}
    cords = []
    for (sx, sy), o in posts.items():
        zc = beams[sy][1]
        y, zp = sy * PY, zc - 0.112
        peg = W.pole(f'Peg_{sx:+d}{sy:+d}', [(sx * 0.803, y, zp + 0.002), (sx * 0.948, y, zp - 0.002)], 0.0110, 0.0100, (peel, end), 60 + sx + 3 * sy, sides=9, seg=0.05, amp=0.001, age=0.5)
        body.append(peg)
        L = K.over_peg(f'Strap_{sx:+d}{sy:+d}', (sx * 0.9330, y, zc), (sx, 0, 0), BR, PR, (sx * 0.8290, y, zp), 0.0105, (0, 0, 1), (0, sy, 0),
                       [ptree[sx, sy], beam_of[sy], W.tree(peg)], turns=2, r=rr, seed=70 + 5 * sx + 9 * sy, mat=rope)
        body += L.out; cords += [(o_.name, t) for o_, t in zip(L.out, L.cords)]

    # ties outside the posts, front to back, lashed; one more low on the left only
    ties = [(-1, 1.035, 0.0225), (1, 1.075, 0.0210), (-1, 0.500, 0.0235)]
    for i, (sx, z, rt) in enumerate(ties):
        tx = sx * (PX + PR + rt + 0.03)
        o = W.pole(f'Tie_{i}', [(tx, -0.356, z + 0.010), (tx + sx * 0.003, 0.0, z), (tx, 0.348, z + 0.004)], rt, rt * 0.86, (peel, end), 30 + i, sides=12, seg=0.075, amp=0.0014, age=0.8)
        d = W.settle(o, [ptree[sx, -1], ptree[sx, 1]], direction=(-sx, 0, 0), floor=False, reach_m=0.08)
        tx -= sx * d
        body.append(o)
        tt = W.tree(o)
        for sy in (-1, 1):
            zt = z + (0.0075 if sy < 0 else 0.003)
            co = [v.co for v in posts[sx, sy].data.vertices if abs(v.co.z - zt) < 0.04]
            pc = Vector((sum(c.x for c in co) / len(co), sum(c.y for c in co) / len(co), zt))
            L = K.square(f'Lash_{i}_{sy:+d}', pc, (0, 0, 1), PR, (tx, pc.y, zt), (0, 1, 0), rt, [ptree[sx, sy], tt], turns=3, r=rr, seed=200 + 7 * i + sy, mat=rope,
                         cords=[t for n, t in cords if n.startswith(f'Strap_{sx:+d}{sy:+d}')])
            body += L.out

    # the stack: packed in section, then every mesh let down until it lies on what is under it
    def top(x):
        e = max(0.0, abs(x) - 0.74)
        return 1.150 + 0.035 * W.n3(x * 2.3 + 4, 0.5, 0) - 0.9 * e - 0.05 * max(0.0, x)
    trees = [(-9, 9, W.tree(o)) for o in sl]
    kinds, logs, fell, thin = {}, [], [], []

    def place(i, poly, R, th, x, z, kind):
        L = rnd.uniform(0.545, 0.605)
        age, y = min(1.0, max(0.0, rnd.gauss(0.42, 0.24))), rnd.uniform(-0.022, 0.018)
        for k in (1.0, 0.98, 0.96, 0.93):   # a piece that jams between its neighbours is split a little thinner
            o = W.log(f'Log_{i:03d}', poly, R, L, (split, bark, end), 1000 + i, age=age)
            W.xform(o, Matrix.Translation((x, y, z + 0.004)) @ Matrix.Rotation(-th, 4, 'Y'))
            xs, zs = [v.co.x for v in o.data.vertices], [v.co.z for v in o.data.vertices]
            if k < 1.0:
                c0 = Vector(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2))
                W.xform(o, Matrix.Translation(c0) @ Matrix.Diagonal((k, 1, k, 1)) @ Matrix.Translation(-c0))
            lo, hi = min(xs) - 0.004, max(xs) + 0.004
            near = [t for p, q, t in trees if p < hi and q > lo] + (list(ptree.values()) if max(-lo, hi) > 0.80 else [])
            try:
                sank = W.settle(o, near, reach_m=0.12, keep=0.0004) - 0.004
            except RuntimeError:
                sank = -1.0
            if sank > -0.007:
                break
            thin.append(i)
            if k == 0.93:
                raise RuntimeError(f'Log_{i:03d} ({kind}, x {x:.3f}, z {z:.3f}) jams')
            bpy.data.objects.remove(o, do_unlink=True)
        trees.append((lo, hi, W.tree(o)))
        logs.append(o); fell.append(sank); kinds[kind] = kinds.get(kind, 0) + 1
        return sank
    W.pack(-STACK_X, STACK_X, 0.069, top, POOL, SEED, place, big=THICK, share=0.62)
    for o in logs:   # the pile was laid with 0.4 mm of air; 0.8 mm of growth closes every contact
        nn = [v.normal.copy() for v in o.data.vertices]
        for v, d in zip(o.data.vertices, nn):
            v.co += d * 0.0008
        o.data.update()
    body += logs
    # thin split sticks pushed into the gaps from behind, so one does not look through the pile; none reaches the front
    thinst, lt = [], [W.tree(o) for o in logs + sl]
    for i, poly in enumerate(W.gaps(logs, -STACK_X, STACK_X, 0.071, 1.19)):
        c = [sum(p[k] for p in poly) / len(poly) for k in (0, 1)]
        ya, yb, ag = rnd.uniform(0.0, 0.09), rnd.uniform(0.225, 0.282), rnd.uniform(0.3, 0.8)
        for k in (1.0, 0.92, 0.84, 0.74, 0.62):   # a stick that jams is split a little thinner
            o = W.kindling(f'Log_K{i:03d}', [(c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k) for p in poly], ya, yb, (split, bark, end), 3000 + i, age=ag)
            try:
                W.settle(o, lt, reach_m=0.05, back_m=0.003)
                break
            except RuntimeError as e:
                err = e
                bpy.data.objects.remove(o, do_unlink=True)
        else:
            print('QP05_STICK', err)
            continue
        lt.append(W.tree(o)); thinst.append(o)
    body += thinst

    # roof: seven old boards nearly edge to edge on the beams, six more over the joints; uneven ends, one broken corner each layer
    rf = random.Random(77)
    for _ in range(24):   # (keeps the chips in front of the shed where they were before the roof was rebuilt)
        rnd.random()

    def lay(name, x, w, ln, t, dy, seed, on, yaw=0.0, **kw):
        o = W.board(name, w, ln, t, (board,), seed, wear=1.0, **kw)
        z = (ZF + ZB) / 2 + 0.16
        W.xform(o, Matrix.Translation((x, 0, z)) @ Matrix.Rotation(SLOPE, 4, 'X') @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation((0, dy, 0)))
        rest(o, on)
        return o

    def rest(o, on):
        """Let a board down so that it lies as low as it can: rolled and pitched a little until it bears at both sides."""
        W.settle(o, on, floor=False, reach_m=0.25)
        co = np.array([v.co for v in o.data.vertices])
        c = Vector(((co[:, 0].min() + co[:, 0].max()) / 2, 0.0, co[:, 2].mean()))
        at = [0.0, 0.0]

        def pose(a, b):
            return Matrix.Translation(c + Vector((0, 0, 0.012))) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(b, 4, 'X') @ Matrix.Translation(-c)
        for step in (0.012, 0.005, 0.002):
            for ax in (0, 1, 0, 1):
                best = None
                for k in (-2, -1, 0, 1, 2):
                    q = list(at); q[ax] += k * step
                    o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
                    M_ = pose(*q)
                    W.xform(o, M_)
                    try:
                        t = W.settle(o, on, floor=False, reach_m=0.08, back_m=0.03)
                    except RuntimeError:
                        continue
                    if best is None or t > best[0] + 1e-6:
                        best = (t, q)
                at = best[1]
        o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
        W.xform(o, pose(*at))
        W.settle(o, on, floor=False, reach_m=0.08, back_m=0.03)
    lower = [(0.238, 0.655, 0.027, 0.000), (0.276, 0.620, 0.030, -0.024), (0.238, 0.672, 0.028, 0.004), (0.282, 0.615, 0.029, 0.002), (0.246, 0.676, 0.027, -0.002), (0.268, 0.606, 0.030, 0.002), (0.242, 0.655, 0.028, -0.012)]
    gaps_ = [0.010, 0.022, 0.008, 0.017, 0.012, 0.020]
    x, lo, seam = -(sum(b[0] for b in lower) + sum(gaps_)) / 2, [], []
    for i, (w, ln, t, dy) in enumerate(lower):
        lo.append(lay(f'Board_L{i}', x + w / 2, w, ln, t, dy, 300 + i, btree + ([t_ for n_, t_ in cords if n_.startswith(('Strap_-1' if i == 0 else 'Strap_+1'))] if i in (0, 6) else []), yaw=rf.uniform(-0.007, 0.007), cracks=(2, 1, 3, 2, 2, 1, 2)[i], cup=rf.uniform(0.0005, 0.0025),
                      bow=rf.uniform(-0.001, 0.0015), twist=rf.uniform(-0.0015, 0.0015), bite={1: (-1, -1, 0.10, 0.07), 5: (1, -1, 0.09, 0.13)}.get(i)))
        body.append(lo[-1])
        x += w
        if i < 6:
            seam.append(x + gaps_[i] / 2); x += gaps_[i]
    lt = [W.tree(o) for o in lo]
    upper = [(0.196, 0.612, 0.025, -0.020), (0.158, 0.664, 0.028, 0.004), (0.214, 0.600, 0.024, -0.004), (0.172, 0.670, 0.027, -0.006), (0.226, 0.612, 0.025, 0.006), (0.164, 0.640, 0.028, -0.022)]   # every one reaches under both poles
    thick, line = [u[2] for u in upper], [-PY + 0.004, PY - 0.012]

    def top_of(o):   # how high the board stands under the two poles
        t = W.tree(o)
        xs = [v.co.x for v in o.data.vertices]
        a, b = min(xs), max(xs)
        hit = [t.ray_cast(Vector((a + (b - a) * f, y, 2.0)), Vector((0, 0, -1)), 2.0)[0] for y in line for f in (0.2, 0.35, 0.5, 0.65, 0.8)]
        return [max(h.z for h in hit[k:k + 5] if h) for k in (0, 5)]
    for go in range(3):   # the poles bear on every upper board only if these stand about equally high: pick thicker and thinner boards
        up = [lay(f'Board_U{i}', seam[i] + (0.008, -0.006, 0.012, 0.004, -0.010, 0.004)[i], w, ln, thick[i], dy, 320 + i, lt + btree, yaw=(0.022, -0.015, 0.034, -0.012, 0.018, -0.028)[i], cracks=(1, 2, 2, 1, 2, 1)[i],
                  cup=(0.003, -0.002, 0.003, 0.002, 0.003, -0.002)[i], bow=(0.001, 0.002, 0.0, 0.002, 0.001, 0.0)[i], twist=(0.002, -0.002, 0.003, -0.002, 0.002, 0.002)[i],
                  bite={2: (1, -1, 0.10, 0.15), 4: (-1, 1, 0.06, 0.08)}.get(i)) for i, (w, ln, _, dy) in enumerate(upper)]
        h = np.array([top_of(o) for o in up])
        dev = (h - np.median(h, axis=0)).mean(1)
        facts['upper_boards_mm'] = {'thick': [round(1000 * t, 1) for t in thick], 'off_level': [round(1000 * d, 1) for d in dev]}
        if go < 2:
            thick = [min(0.034, max(0.020, t - d)) for t, d in zip(thick, dev)]
            for o in up:
                bpy.data.objects.remove(o, do_unlink=True)
    body += up
    # a pole right above each beam presses the boards down: bent to lie on every upper board, its ends roped to the beam
    tops = lt + [W.tree(o) for o in up]
    facts['press_gap_mm'] = {}
    for sy, r0, r1 in ((-1, 0.0215, 0.0180), (1, 0.0190, 0.0165)):
        yp = sy * PY + (0.004 if sy < 0 else -0.012)

        def need(x, r):   # lowest height of the pole's axis at x
            h = -1.0
            for q in range(-6, 7):
                dy = r * q / 6.5
                for t in tops:
                    c = t.ray_cast(Vector((x, yp + dy, 2.0)), Vector((0, 0, -1)), 2.0)[0]
                    if c is not None:
                        h = max(h, c.z + math.sqrt(r * r - dy * dy))
            return h
        gx = np.linspace(-0.92, 0.92, 185)
        E = np.array([need(x, r0 + (r1 - r0) * (x + 1) / 2) for x in gx])
        kx = np.array([-1.008] + [(min(v.co.x for v in o.data.vertices) + max(v.co.x for v in o.data.vertices)) / 2 for o in up] + [1.008])
        kz = np.array([0.0] + [E[abs(gx - x) < 0.07].max() for x in kx[1:-1]] + [0.0])
        for _ in range(60):   # the lowest smooth line through those points that enters no board
            kz[0], kz[-1] = kz[1] - 0.004, kz[-2] - 0.004
            z = np.interp(gx, kx, kz)
            c = z - E
            for j in range(1, len(kx) - 1):
                m = abs(gx - kx[j]) < 0.10
                kz[j] -= 0.6 * (c[m].min() + 0.0012)
        o = W.pole(f'Press_{sy:+d}', [(x, yp + 0.003 * math.sin(5 * x + sy), z) for x, z in zip(kx, kz)], r0, r1, (peel, end), 21 + sy, sides=12, seg=0.05, amp=0.0010, age=0.9)
        body.append(o)
        pt = W.tree(o)
        gap = np.zeros(len(gx))
        for j, x_ in enumerate(gx):   # the pole as it is, bark and bend included, over the boards as they are
            g_ = []
            for q in range(-4, 5):
                y_ = yp + 0.003 * math.sin(5 * x_ + sy) + r1 * q / 5
                a_ = pt.ray_cast(Vector((x_, y_, 0.9)), Vector((0, 0, 1)), 2.0)[0]
                b_ = [c.z for t in tops if (c := t.ray_cast(Vector((x_, y_, 2.0)), Vector((0, 0, -1)), 2.0)[0]) is not None]
                if a_ and b_:
                    g_.append(a_.z - max(b_))
            gap[j] = min(g_) if g_ else 9
        facts['press_gap_mm'][sy] = [round(1000 * float(gap[(gx > min(v.co.x for v in u.data.vertices)) & (gx < max(v.co.x for v in u.data.vertices))].min()), 1) for u in up]
        for sx in (-1, 1):
            xk = sx * 0.9790
            zs = [v.co for v in o.data.vertices if abs(v.co.x - xk) < 0.03]
            a = Vector((xk, sum(c.y for c in zs) / len(zs), sum(c.z for c in zs) / len(zs)))
            zb = [v.co for v in beams[sy][0].data.vertices if abs(v.co.x - xk) < 0.03]
            b = Vector((xk, sum(c.y for c in zb) / len(zb), sum(c.z for c in zb) / len(zb)))
            L = K.cinch(f'Cinch_{sx:+d}{sy:+d}', a, (r0 if sx < 0 else r1), b, BR * 0.97, (1, 0, 0), [pt, beam_of[sy], ptree[sx, sy]], beside=[lt[0 if sx < 0 else 6]], turns=3, wraps=2, r=rr, seed=400 + 3 * sx + sy, mat=rope,
                        cords=[t for n, t in cords if n.startswith(f'Strap_{sx:+d}{sy:+d}')])
            body += L.out

    # fallen pieces in front, each let down flat and pushed up until it touches; bark flakes beside them
    near = [W.tree(o) for o in logs if min(v.co.z for v in o.data.vertices) < 0.3] + [W.tree(o) for o in sl] + list(ptree.values())
    for i, (kind, x, yaw, flat, ln, sd) in enumerate((('half', -0.46, 1.36, 90, 0.44, 501), ('quarter_fat', 0.30, -1.22, 186, 0.50, 502), ('wedge', 0.07, 0.42, 118, 0.33, 503))):
        r2 = random.Random(sd)
        poly, R = W.section(kind, r2)
        o = W.log(f'Fallen_{i}', poly, R, ln, (split, bark, end), sd, age=(0.15, 0.55, 0.05)[i], detail=1.15)
        W.xform(o, Matrix.Translation((x, -0.62, 0.25)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.radians(flat + 90), 4, 'Y'))
        W.xform(o, Matrix.Translation((0, 0, -min(v.co.z for v in o.data.vertices))))
        W.settle(o, near, direction=(0, 1, 0), floor=False, reach_m=0.6)
        near.append(W.tree(o)); detail.append(o)
    for i in range(7):
        x = (-0.62, -0.30, -0.22, 0.12, 0.36, 0.47, 0.60)[i] + rnd.uniform(-0.03, 0.03)
        args = (rnd.uniform(0.018, 0.034), rnd.uniform(0.045, 0.085), 0.006, (bark if i % 3 else split,))
        for sd in range(600 + i, 700, 10):
            o = W.board(f'Flake_{i}', *args, sd, cracks=0, cup=0.003, bow=0.002, step=0.03, ragged=0.8)
            dirs = [(o.data.loops[q].vertex_index, o.data.loops[p.loop_start + (q - p.loop_start + 1) % p.loop_total].vertex_index) for p in o.data.polygons for q in p.loop_indices]
            if len(set(dirs)) == len(dirs):
                break
            bpy.data.objects.remove(o, do_unlink=True)   # a sliver whose outline folded over
        W.xform(o, Matrix.Translation((x, -0.72, 0.1)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z'))
        W.xform(o, Matrix.Translation((0, 0, -min(v.co.z for v in o.data.vertices))))
        W.settle(o, near, direction=(0, 1, 0), floor=False, reach_m=0.7)
        near.append(W.tree(o)); detail.append(o)

    facts.update({'logs': len(logs), 'sticks': len(thinst), 'kinds': kinds, 'thinned': thin, 'fell_mm': [round(1000 * min(fell), 1), round(1000 * sum(fell) / len(fell), 1), round(1000 * max(fell), 1)]})
    print('QP05_WORN', len(W.WORN), W.WORN[:12])
    facts['deep'] = sorted(((round(max(abs(v.co.y) for v in o.data.vertices), 4), o.name) for o in body), reverse=True)[:8]
    facts['high'] = sorted(((round(max(v.co.z for v in o.data.vertices), 4), o.name) for o in body), reverse=True)[:4]
    for tag, obs in (('body', body), ('all', body + detail)):
        co = np.array([v.co for o in obs for v in o.data.vertices])
        facts[tag] = [np.round(co.min(0), 4).tolist(), np.round(co.max(0), 4).tolist()]
    facts['tris'] = {k: sum(C.tri_count(o) for o in obs) for k, obs in (('logs', logs), ('body', body), ('detail', detail))}
    print('QP05_BUILD', json.dumps(facts))
    return body, detail, facts


def twelve(out):
    """One of each of the twelve split sections side by side, ends towards the camera."""
    split, bark, end = M.split_mat(), M.bark_mat(), M.end_mat()
    for i, k in enumerate(W.KINDS):
        r = random.Random(900 + i)
        poly, R = W.section(k, r)
        o = W.log(f'Kind_{k}', poly, R, 0.58, (split, bark, end), 950 + i, age=0.1 + 0.07 * i)
        W.xform(o, Matrix.Translation(((i % 6) * 0.30, (i // 6) * -0.85, 0)) @ Matrix.Rotation(0.55, 4, 'Z') @ Matrix.Rotation(r.uniform(0, 6.28) if i % 2 else 0.4, 4, 'Y'))
        W.xform(o, Matrix.Translation((0, 0, -min(v.co.z for v in o.data.vertices))))
    C.render_quick_view([o for o in bpy.context.scene.objects if o.type == 'MESH'], Path(out), az_deg=-4, el_deg=38, dist_mult=1.3, lens=50, res=(1800, 1100))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == 'twelve':
        twelve(Path(a[1]).resolve())
    elif a[0] in ('grey', 'model'):
        build()
        if a[0] == 'grey':
            M.grey_all()
        Path(a[1]).resolve().parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(a[1]).resolve()))
    elif a[0] == 'export':
        import build_qp05_export
        build_qp05_export.run(*build())
