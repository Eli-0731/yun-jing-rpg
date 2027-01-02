"""QN06: what lies on the floor of the ruined house, fifth round: the heap of tiles and wall earth under the hole, the rafters that came down, the floor with its
leaves, and the toppled stool. References: art/references/QN06/ruin-r5-cand-2.png, props-three-view-cand-1.png, art/references/QN07/clean-props-three-view-cand-1.png.

The heap is not arranged by hand: the pieces were dropped and left to settle (rigid bodies); where each came to rest is kept in qn6_heaps.json, so a
rebuild gives the same heap. Delete an entry there to drop it again.
"""
from math import sin, cos, pi, hypot, exp, sqrt, atan2
from pathlib import Path
import json
import random
import bpy
from mathutils import noise, Matrix, Euler
from mathutils.bvhtree import BVHTree
import qn5_kit as K
from qn5_kit import V, P, G, F, S
import qn5_mats as MM
import qn6_roof as RF
import qn6_plants as PL

ID = 'QN06'
REF = 'art/references/QN06/ruin-r5-cand-2.png'
STORE = Path(__file__).with_name('qn6_heaps.json')


# ------------------------------------------------------------------ pieces: each is drawn at a place M, always the same for the same seed
def outline(rng, rx, ry, n=7):
    """A broken piece's outline: straight breaks, no two alike."""
    a = sorted(rng.uniform(0, 2 * pi) for _ in range(3))
    pts = []
    for i in range(n):
        t = 2 * pi * (i + rng.uniform(-.28, .28)) / n
        k = rng.uniform(.70, 1.08)
        pts.append((rx * k * cos(t), ry * k * sin(t)))
    return pts


def shard(b, M, seed, size, tv, moss=.3, sag=.044, half=.106, t=.012, cover=True, rough=.0015, flat=False):
    """Part of a curved tile (or, flat, of the plaster): its breaks are rough and paler."""
    rng = random.Random(seed)
    ox = rng.uniform(-.4, .4) * max(0, half - size * .5)
    pts = outline(rng, size * rng.uniform(.42, .6), size * rng.uniform(.34, .55), rng.choice((5, 6, 7)))
    s = 1 if cover else -1
    z = lambda x: 0.0 if flat else s * sag * (1 - ((x + ox) / half) ** 2) - s * sag * (1 - (ox / half) ** 2)
    n = len(pts)
    q = lambda x, y, lay, k: M @ V((x, y, z(x) + (t if lay else 0) + rough * noise.noise(V((x * 60, y * 60, seed + lay * 9)))))
    rows = {}
    for lay in (0, 1):
        m = b.vert(q(0, 0, lay, 0), tv, moss=moss)
        r1 = [b.vert(q(x * .55, y * .55, lay, 1), tv, moss=moss) for x, y in pts]
        r2 = [b.vert(q(x, y, lay, 2), tv, moss=moss) for x, y in pts]
        o = 0 if lay else .4
        for i in range(n):
            j = (i + 1) % n
            f, g = (m, r1[i], r1[j]), [(o, 0), (o + pts[i][0] * .55, pts[i][1] * .55), (o + pts[j][0] * .55, pts[j][1] * .55)]
            b.face(f if lay else f[::-1], g if lay else g[::-1], buv=g if lay else g[::-1])
            f, g = (r1[i], r2[i], r2[j], r1[j]), [(o + pts[i][0] * .55, pts[i][1] * .55), (o + pts[i][0], pts[i][1]), (o + pts[j][0], pts[j][1]), (o + pts[j][0] * .55, pts[j][1] * .55)]
            b.face(f if lay else f[::-1], g if lay else g[::-1], buv=g if lay else g[::-1])
        rows[lay] = r2
    u = 0.0
    for i in range(n):
        j = (i + 1) % n
        l = hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
        e = [b.vert(b.v[k], min(1, tv + .25), moss=moss * .3) for k in (rows[0][i], rows[0][j], rows[1][j], rows[1][i])]
        g = [(1 + u, 0), (1 + u + l, 0), (1 + u + l, t), (1 + u, t)]
        b.face(e, g, buv=g, smooth=False); u += l


def lump(b, M, seed, size, tv, moss=.0, boxy=.2):
    """A broken mud brick: flat faces left from the mould, slanting breaks. size: half lengths."""
    import bmesh
    rng = random.Random(seed)
    bm = bmesh.new()
    j = lambda: rng.uniform(1 - boxy, 1)
    cut = rng.choice((-1, 1)), rng.uniform(.1, .7)
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                x_ = x if x != cut[0] else x * (1 - cut[1] * rng.random())
                for _ in range(2):
                    bm.verts.new((x_ * size[0] * j(), y * size[1] * j(), z * size[2] * j()))
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces or v in set(g for g in r['geom_interior'] + r['geom_unused'])], context='VERTS')
    bm.normal_update()
    u = 0.0
    for f in bm.faces:
        n = f.normal
        sx = n.cross(V((0, 0, 1)) if abs(n.z) < .8 else V((0, 1, 0))).normalized(); sy = n.cross(sx)
        g = [(v.co.dot(sx) + u, v.co.dot(sy)) for v in f.verts]
        b.face([b.vert(M @ v.co, tv, moss=moss) for v in f.verts], g, buv=g, smooth=False)
        u += .4
    bm.free()


def piece(bufs, p, M):
    k, sd = p['k'], p['seed']
    if k == 'tile':
        RF.tile(bufs['tile'], M @ Matrix.Translation(V((0, -RF.LT / 2, -.022))), True, sd, p['tv'], p['moss'], True, seg=5, broken=p.get('broken', 0.0))
    elif k == 'shard':
        shard(bufs['tile'], M, sd, p['size'], p['tv'], p['moss'], cover=p.get('up', True))
    elif k == 'flake':
        shard(bufs['lime'], M, sd, p['size'], p['tv'], p['moss'], t=.016, flat=True)
    else:
        lump(bufs['mud'], M, sd, p['size'], p['tv'], 0.0, p.get('boxy', .28))


def mound(x, y, sx, sy, h, seed):
    r = hypot(x / sx, y / sy)
    k = max(0.0, 1 - r) ** 1.4
    return h * k * (1 + .5 * noise.noise(V((x * 2.2, y * 2.2, seed)))) + .030 * k ** .4 * noise.noise(V((x * 7, y * 7, seed))) + .010 * noise.noise(V((x * 19, y * 19, seed))) * min(1, k * 4)


def settle(key, pcs, starts, ground, walls=(), frames=150):
    """Drop the pieces; returns where each one came to rest. Kept in qn6_heaps.json."""
    store = json.loads(STORE.read_text(encoding='utf-8')) if STORE.exists() else {}
    if key in store and len(store[key]) == len(pcs):
        return [Matrix([r[i:i + 4] for i in (0, 4, 8)] + [(0, 0, 0, 1)]) for r in store[key]]
    sc = bpy.context.scene
    old = [o for o in sc.objects]
    m = bpy.data.materials.new('sim')
    act, pas = [], []
    for p, M in zip(pcs, starts):
        bufs = dict(tile=K.buf(), lime=K.buf(), mud=K.buf())
        piece(bufs, p, Matrix.Identity(4))
        o = next(b for b in bufs.values() if b.f).obj('sim', m, 0)
        o.matrix_world = M; act.append(o)
    b = K.buf(); n = 44
    K.grid(b, lambda i, j: V(((i / n - .5) * 7, (j / n - .5) * 7, ground((i / n - .5) * 7, (j / n - .5) * 7))), n, n, lambda i, j: (i, j), lambda i, j: (i, j))
    pas.append(b.obj('sim', m, 0))
    for (x0, y0), (x1, y1) in walls:
        me = bpy.data.meshes.new('sim'); me.from_pydata([(x0, y0, -1), (x1, y1, -1), (x1, y1, 4), (x0, y0, 4)], [], [(0, 1, 2, 3)])
        o = bpy.data.objects.new('sim', me); sc.collection.objects.link(o); pas.append(o)
    bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world; w.substeps_per_frame = 12; w.solver_iterations = 14; w.point_cache.frame_end = frames
    for grp, kind in ((act, 'ACTIVE'), (pas, 'PASSIVE')):
        for o in sc.objects:
            o.select_set(o in grp)
        bpy.context.view_layer.objects.active = grp[0]
        bpy.ops.rigidbody.objects_add(type=kind)
        for o in grp:
            r = o.rigid_body
            r.collision_shape = 'MESH' if kind == 'PASSIVE' else 'CONVEX_HULL'
            r.friction, r.restitution, r.use_margin, r.collision_margin = .92, 0.0, True, .0015
            if kind == 'ACTIVE':
                r.mass, r.linear_damping, r.angular_damping = .6, .25, .55
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    res = [o.evaluated_get(dg).matrix_world.copy() for o in act]
    sc.frame_set(1)
    bpy.ops.rigidbody.world_remove()
    for o in act + pas:
        bpy.data.objects.remove(o, do_unlink=True)
    store[key] = [[round(M[i][j], 5) for i in range(3) for j in range(4)] for M in res]
    STORE.write_text('{\n' + ',\n'.join(f' "{k}": [\n  ' + ',\n  '.join(json.dumps(r) for r in v) + '\n ]' for k, v in store.items()) + '\n}\n', encoding='utf-8')
    return res


def over(objs):
    """A function giving the highest point (and normal) of these objects at x, y."""
    vs, fs = [], []
    for o in objs:
        n = len(vs); vs += [tuple(v.co) for v in o.data.vertices]; fs += [tuple(i + n for i in p.vertices) for p in o.data.polygons]
    t = BVHTree.FromPolygons(vs, fs)
    def at(x, y):
        h = t.ray_cast(V((x, y, 9)), V((0, 0, -1)))
        return (h[0], h[1] if h[1].z > 0 else -h[1]) if h[0] else (None, None)
    return at


# ------------------------------------------------------------------ dry leaves and twigs
def dry_mat(name='DryLeaf'):
    return PL.leaf_mat(name, mid=(.205, .116, .056), old=(.318, .205, .108), dead=(.098, .056, .034), vein=.40, rough=.86, nv=6.0)


BROAD = PL.OVATE


def fall(lvs, rng, p, n, size, lay=.0):
    """A fallen leaf lying at p on a surface with normal n: curled up at the rim, never quite flat."""
    a = rng.uniform(0, 2 * pi)
    d = V((cos(a), sin(a), 0)); d = (d - n * d.dot(n)).normalized()
    d = (d + n * rng.uniform(.02, .30)).normalized()
    ln = size * rng.uniform(.7, 1.3)
    i = rng.random() < .45
    lvs[i].add(p + n * (.003 + lay), d, n, ln, ln * (rng.uniform(.26, .36) if not i else rng.uniform(.40, .52)), rng.choice((rng.uniform(.0, .5), rng.uniform(.4, .8), rng.uniform(.7, 1))), rng.uniform(.1, .9), rng.uniform(.05, .5), rng.random() * 60, curl=rng.uniform(-.2, .8))


def twig(b, rng, p, ln, r, z=.004):
    a = rng.uniform(0, 2 * pi); q = [V(p) + V((0, 0, z))]
    for _ in range(4):
        a += rng.gauss(0, .35)
        q.append(q[-1] + V((cos(a), sin(a), rng.uniform(-.06, .08))) * ln / 4)
        q[-1].z = max(z * .6, q[-1].z)
    P.tube(b, q, lambda t: r * (1 - .55 * t), 4, rng.random())


# ------------------------------------------------------------------ the heap
HX, HY = 2.25, 1.75                                                                         # where the heap's origin stands in the room


def mats():
    return dict(tile=MM.rooftile('HeapTile', .55, 1.45), lime=MM.lime('HeapLime', 71), mud=MM.adobe('HeapMud', 72, base=(.285, .208, .142)), earth=ground_mat('HeapEarth', wet=(.45, .45, 1.0)), leaf=dry_mat(), twig=PL.stem_mat('Twig', (.150, .105, .068), (.230, .170, .110)),
                wood=MM.wood('FallenWood', base=(.135, .100, .070), foot=None, weather=.8, checks=1.0, along=1.0, across=.45, grime=.35), torn=MM.wood('TornWood', base=(.200, .148, .100), foot=None, weather=.35, checks=.6, along=.5, across=.25))


def tile_heap():
    rng = random.Random(12)
    M = mats()
    g = lambda x, y: mound(x, y, 1.42, 1.22, .20, 4.0) if hypot(x / 1.42, y / 1.22) < 1 else 0.0
    pcs, st = [], []
    lay = [(30, .92, .80)] * 3 + [(24, .74, .66)] * 3 + [(17, .56, .52)] * 3 + [(10, .40, .38)] * 3
    z = .42
    for n, rx, ry in lay:
        got = []
        for _ in range(900):
            if len(got) == n:
                break
            a, r = rng.uniform(0, 2 * pi), sqrt(rng.random())
            x, y = rx * r * cos(a) * 1.25, ry * r * sin(a) * 1.2
            if all(hypot(x - q[0], y - q[1]) > .215 for q in got) and x < .72 and y < .72:
                got.append((x, y))
        for x, y in got:
            u = rng.random()
            sd = len(pcs) + 500
            if u < .50:
                p = dict(k='tile', seed=sd, tv=max(0, min(1, rng.gauss(.45, .2))), moss=rng.uniform(.2, .8), broken=1.0 if rng.random() < .35 else 0.0)
            elif u < .86:
                p = dict(k='shard', seed=sd, size=rng.uniform(.09, .17), tv=max(0, min(1, rng.gauss(.45, .2))), moss=rng.uniform(.2, .8))
            elif u < .94:
                p = dict(k='mud', seed=sd, size=(rng.uniform(.05, .11), rng.uniform(.045, .075), rng.uniform(.035, .055)), tv=rng.uniform(.2, .8), moss=0.0, boxy=rng.uniform(.18, .34))
            else:
                p = dict(k='flake', seed=sd, size=rng.uniform(.08, .16), tv=rng.uniform(.3, .7), moss=.25)
            pcs.append(p)
            st.append(Matrix.Translation(V((x, y, z + rng.uniform(-.02, .02)))) @ Euler((rng.gauss(0, .5) + pi * (rng.random() < .22), rng.gauss(0, .5), rng.uniform(0, 6.28))).to_matrix().to_4x4())
        z += .16
    at = settle('TileHeap', pcs, st, g, [((.86, -3), (.86, .86)), ((.86, .86), (-3, .86))], 190)
    bufs = dict(tile=K.buf(), lime=K.buf(), mud=K.buf())
    for p, m in zip(pcs, at):
        if m.translation.z > -.3 and hypot(m.translation.x / 1.5, m.translation.y / 1.35) < 1:
            piece(bufs, p, m)
    b, nx, ny = K.buf(), 52, 46                                                             # the earth of the wall, washed down and out over the floor
    def e(i, j):
        x, y = -1.55 + 2.40 * i / nx, -1.35 + 2.20 * j / ny
        r = hypot(x / 1.42, y / 1.22)
        return V((x, y, g(x, y) + .006 - .030 * max(0, min(1, (r - .74) / .26)) ** 2 + .006 * noise.noise(V((x * 9, y * 9, 2)))))
    K.grid(b, e, nx, ny, lambda i, j: (i * .046, j * .048), lambda i, j: (i * .046, j * .048), .5)
    earth = b.obj('Earth', M['earth'], 0)
    me = earth.data
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(hypot(v.co.x / 1.42, v.co.y / 1.22) > 1.03 for v in f.verts)], context='FACES'); bm.to_mesh(me); bm.free()
    obs = [earth] + [x.obj(n, M[n], 35 if n != 'mud' else 50) for n, x in (('tile', bufs['tile']), ('lime', bufs['lime']), ('mud', bufs['mud'])) if x.f]
    up = over(obs)
    lv, tw, sp = (PL.Leaves(PL.DRY), PL.Leaves(BROAD)), K.buf(), K.buf()
    for _ in range(150):
        a, r = rng.uniform(0, 2 * pi), 1.3 * sqrt(rng.random())
        x, y = r * cos(a), r * sin(a) * .9
        h, n = up(x, y)
        if h and x < .78 and y < .78:
            fall(lv, rng, h, n, .080)
    for _ in range(26):
        x, y = rng.gauss(0, .55), rng.gauss(0, .5)
        h, n = up(x, y)
        if h and x < .7 and y < .7:
            twig(tw, rng, h, rng.uniform(.10, .30), rng.uniform(.0018, .0035))
    wd = []
    for i in range(7):                                                                       # splintered ends of rafters stuck in it
        x, y = rng.uniform(-.75, .5), rng.uniform(-.6, .5); a = rng.uniform(0, 6.28); d = V((cos(a), sin(a), rng.uniform(.0, .28))).normalized()
        h, n = up(x, y); q = h + V((0, 0, .03)); ln = rng.uniform(.22, .5)
        wd.append(K.timber(f'Bit{i}', M['wood'], [q - d * ln / 2, q, q + d * ln / 2], .050, .044, ch=.006, seg=.2, rough=.004, corner=1, seed=60 + i, tv=rng.random(), caps=(True, False)))
        RF.torn(sp, q + d * ln / 2, d, (0, 0, 1), .048, .042, 80 + i, (.07, .22), tv=.5)
    obs += [l.obj(f'Leaves{i}', M['leaf'], 20) for i, l in enumerate(lv)] + [ tw.obj('Twigs', M['twig'], 0), P.outward(sp.obj('Torn', M['torn'], 30))] + wd
    return flat(obs, name_zh='破洞底下的碎瓦堆', note='塌角的瓦連著牆土掉下來堆成的：一百五十多片整瓦、碎瓦、土坯塊和灰泥片用物理模擬落定，不是手擺的；上面落了枯葉、細枝，插著幾截斷椽。原點在堆的正下方。', info=dict(double_sided=True), sink=True, boxes=[(-.95, -.75, 0, .80, .80, .30)],
                close=[((-1.5, -1.9, 1.2), (-.1, 0, .12)), ((-.9, -1.1, .7), (-.1, 0, .15))])


def flat(obs, name_zh, note, info, boxes, close=None, atlas=2048, reference=REF, groups=None, origin='貼地的中心', sink=False, **k):
    """Common tail: nothing under the floor, centred the way the room wants it."""
    for o in obs if not sink else ():
        for v in o.data.vertices:
            v.co.z = max(0.0, v.co.z)
    gs = groups or {'Main': obs}
    at = atlas if isinstance(atlas, dict) else {g: atlas for g in gs}
    info = dict(info)
    boxes = [b if len(b) == 2 else (b[:3], b[3:]) for b in boxes] if boxes else boxes
    lo = min(v.co.z for o in obs for v in o.data.vertices)
    if lo:
        for o in obs:
            o.data.transform(Matrix.Translation(V((0, 0, -lo))))
    if sink:                                                                                 # its rim goes under the floor: put it this much lower
        info['mountOffsetZ'] = round(lo, 4)
    return dict(name_zh=name_zh, note=note, origin=origin, reference=reference, groups=gs, atlas=at, sharpen={g: .5 for g in gs}, sharpen_normal={g: .3 for g in gs}, ao_floor={g: .24 for g in gs}, boxes=boxes, info=info, close=close, **k)


# ------------------------------------------------------------------ the rafters that came down
def fallen_rafters():
    rng = random.Random(31)
    M = mats()
    b, obs = K.buf(), []
    T = lambda n, pts, w, h, s, tv=.5, **k: obs.append(K.timber(n, M['wood'], pts, w, h, seed=s, tv=tv, **{**dict(ch=.008, seg=.24, rough=.005, corner=1), **k}))
    # origin in the room: (2.30, 1.85). The long one leans from the heap into the corner, under the tiles on the wall
    a, e = V((-.92, -.98, .10)), V((.50, .44, 2.52))
    T('Leaning', [a, a.lerp(e, .3) + V((.02, 0, .01)), a.lerp(e, .7) + V((-.015, .01, 0)), e], .098, .098, 1, .55, round_=12, ch=.004, rough=.011, caps=(True, False))
    RF.torn(b, e, e - a, (1, 0, 0), .090, .090, 2, (.10, .30), 4, 3, round_=True)
    for i, (x, y, z, ang, el, ln, w, rd) in enumerate(((-1.02, -.98, .035, .22, .015, 1.55, .062, 0), (-.62, -.42, .20, 2.5, .10, 1.15, .058, 0), (.12, -1.05, .036, -.62, .02, .95, .060, 0), (-1.38, -.25, .036, 1.15, .01, .62, .055, 0), (.34, -.55, .22, 1.9, .22, .85, .056, 0), (-.25, .28, .24, .5, .30, .90, .060, 0))):
        d = V((cos(ang) * cos(el), sin(ang) * cos(el), sin(el))); p = V((x, y, z)); q0, q1 = p - d * ln / 2, p + d * ln / 2
        tv = rng.uniform(.3, .85)
        T(f'Down{i}', [q0, p + V((0, 0, .006)), q1], w, .060, 10 + i, tv, caps=(bool(i % 2), False))
        RF.torn(b, q1, d, (0, 0, 1), w * .96, .057, 30 + i, (.10, .34), tv=tv)
        if not i % 2:
            RF.torn(b, q0, -d, (0, 0, 1), w * .96, .057, 50 + i, (.06, .20), tv=tv)
    for i in range(16):                                                                      # long splinters
        x, y, a = rng.uniform(-1.5, .6), rng.uniform(-1.2, .0), rng.uniform(0, 6.28)
        RF.torn(b, (x, y, .010 + .05 * rng.random()), (cos(a), sin(a), rng.uniform(-.02, .05)), (0, 0, 1), .018, .009, 90 + i, (.10, .28), 1, 1, tv=rng.random())
    obs.append(P.outward(b.obj('Torn', M['torn'], 30)))
    # only what lies by itself goes down to the floor
    return flat(obs, name_zh='塌下來的椽子', note='一根長的從瓦堆斜靠到牆角、頂著披在牆頭的瓦，六根短的散在瓦堆前面，斷口都劈成長絲，地上還有碎木片。', info={}, boxes=[(-1.1, -1.0, 0, .35, .35, .35)], close=[((-2.2, -2.2, 1.5), (-.2, -.3, .7)), ((-1.3, -1.9, .8), (-.5, -.7, .05))])


# ------------------------------------------------------------------ the floor
def ground_mat(name, wet=None, swept=None, base=None):
    """Beaten earth, decades old: clods and grit trodden in, drying cracks, damp and green where the rain comes in."""
    m, N, L, B, M = MM.start(name)
    P_, px, py, pz = MM.lift(N, L, 0)
    nz = lambda s, d=5, r=.6, st=None: F._nz(N, L, s, detail=d, rough=r, stretch=st, vec=P_)
    t = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 1.6), box=True, blend=.3, keys=('Color', 'Displacement'))
    t2 = S.pbr(N, L, 'BrownMud', S.box_vec(N, L, .95), box=True, blend=.3, keys=('Color', 'Displacement'))
    g1, g2 = ((.35, 1.9, 1.1), (.5, 1.7, .9)) if swept is None else ((.62, 1.45, .7), (.70, 1.35, .6))
    c = G.times(N, L, base or ((.168, .114, .072) if swept is None else (.185, .118, .074)), G.grey(N, L, t['Color'], 'Ground103', *g1))
    c = G.times(N, L, c, G.grey(N, L, t2['Color'], 'BrownMud', *g2))
    k = 1.0 if swept is None else .45                                                        # the broom evens the ground out
    lo = lambda v: tuple(1 - (1 - q) * k for q in v)
    c = MM.mul(N, L, c, F._ramp(N, L, nz(1.3, 6, .66), [(.34, lo((.74, .71, .68))), (.62, lo((1.18, 1.16, 1.12)))]))
    c = MM.mul(N, L, c, F._ramp(N, L, nz(9.0, 6, .68), [(.34, lo((.78, .76, .74))), (.62, lo((1.14, 1.13, 1.11)))]))
    ve = N.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = 3.1
    wv = N.new('ShaderNodeVectorMath'); wv.operation = 'ADD'; L.new(P_, wv.inputs[0])
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 5.0; wn.inputs['Detail'].default_value = 5; L.new(P_, wn.inputs['Vector'])
    ws = N.new('ShaderNodeVectorMath'); ws.operation = 'SCALE'; ws.inputs['Scale'].default_value = .22; L.new(wn.outputs['Color'], ws.inputs[0]); L.new(ws.outputs[0], wv.inputs[1]); L.new(wv.outputs[0], ve.inputs['Vector'])
    dry = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, ve.outputs['Distance'], .003, .014)), F._mask(N, L, nz(1.1, 4), .48, .60))
    c = F._mix(N, L, M('MULTIPLY', dry, .75 if swept is None else .45), c, MM.mul(N, L, c, (.36, .32, .28)))
    vc = N.new('ShaderNodeTexVoronoi'); vc.inputs['Scale'].default_value = 62.0; L.new(P_, vc.inputs['Vector'])
    grit = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, vc.outputs['Distance'], .16, .30)), F._mask(N, L, nz(4.0, 5), .50 if swept is None else .58, .62 if swept is None else .68))
    c = F._mix(N, L, M('MULTIPLY', grit, .55), c, F._ramp(N, L, vc.outputs['Color'], [(.2, (.20, .155, .11)), (.8, (.36, .30, .23))]))
    h = M('ADD', M('MULTIPLY', S.to_fac(N, L, t['Displacement']), 1.0), M('MULTIPLY', S.to_fac(N, L, t2['Displacement']), .7))
    h = M('ADD', h, M('SUBTRACT', M('MULTIPLY', grit, .8), M('MULTIPLY', dry, .9)))
    if wet is not None:                                                                      # (x, y, radius): the rain falls in here
        d = M('SQRT', M('ADD', M('POWER', M('SUBTRACT', px, wet[0]), 2.0), M('POWER', M('SUBTRACT', py, wet[1]), 2.0)))
        k = M('ADD', M('SUBTRACT', 1.0, M('DIVIDE', d, wet[2] * 1.9)), M('MULTIPLY', M('SUBTRACT', nz(2.0, 6, .66), .5), 1.1))
        dk = F._mask(N, L, k, .0, .55)
        c = F._mix(N, L, M('MULTIPLY', dk, .80), c, MM.mul(N, L, c, (.50, .46, .42)))
        c, h, mk = MM.damp_green(N, L, c, h, P_, M('MULTIPLY', F._mask(N, L, k, .15, 1.0), .62), px, py, pz, .8)
    if swept is not None:
        im = N.new('ShaderNodeTexImage'); im.image = swept; im.interpolation = 'Cubic'; im.extension = 'EXTEND'
        uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'; L.new(uv.outputs[0], im.inputs[0])
        sp = N.new('ShaderNodeSeparateColor'); L.new(im.outputs[0], sp.inputs[0])
        line, loose_ = sp.outputs[0], sp.outputs[1]
        c = MM.mul(N, L, c, F._ramp(N, L, line, [(.20, (.77, .76, .745)), (.50, (1, 1, 1)), (.80, (1.19, 1.18, 1.16))]))
        c = F._mix(N, L, M('MULTIPLY', loose_, .40), c, (.290, .205, .135))
        h = M('ADD', M('MULTIPLY', h, .55), M('MULTIPLY', line, 1.7))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
    L.new(F._bump(N, L, h, strength=1.0, dist=.0050), B.inputs['Normal'])
    return m


def skin(M, seed, amp, name='Ground', dip=.010, step=.115):
    """The whole floor as one piece, a few millimetres over the kit's floor tiles; it runs under the walls' foot stones."""
    X0, Y0 = 3.25, 2.75                                              # 8 cm further than the foot stones, no light may come in under them
    nx, ny = int(2 * X0 / step), int(2 * Y0 / step)
    def q(i, j):
        x, y = -X0 + 2 * X0 * i / nx, -Y0 + 2 * Y0 * j / ny
        e = max(0, min(3.17 - abs(x), 2.67 - abs(y)))
        return V((x, y, dip + amp * (noise.noise(V((x * .9, y * .9, seed))) + .5 * noise.noise(V((x * 2.6, y * 2.6, seed + 3)))) + .018 * max(0, 1 - e / .22) ** 2))
    h, out = nx // 2, []
    for k in (0, 1):                                                                         # two sheets, so that each keeps to 2048 px; a lip hangs down where they meet, no light can show there
        b = K.buf()
        K.grid(b, lambda i, j: q(i + k * h, j), h, ny, lambda i, j: ((i + k * h) / nx, j / ny), lambda i, j: (i * step, j * step), .5)
        K.grid(b, lambda i, j: q(h, j) if i == k else V((0, q(h, j).y, 0)), 1, ny, lambda i, j: (.5, j / ny), lambda i, j: (40 + i * .012, j * step), .5, small=.5)
        out.append(b.obj(f'{name}{"LR"[k]}', M, 0))
    return out


def floor_litter():
    rng = random.Random(77)
    M = mats()
    gs = skin(ground_mat('RuinFloor', wet=(2.0, 1.5, 1.9)), 5, .007)
    up = over(gs)
    bufs = dict(tile=K.buf(), lime=K.buf(), mud=K.buf())
    lv, tw = (PL.Leaves(PL.DRY), PL.Leaves(BROAD)), K.buf()
    def spot():
        """Leaves drift to the walls and the heap and lie thin where one walks."""
        while True:
            x, y = rng.uniform(-3.05, 3.05), rng.uniform(-2.55, 2.55)
            e = min(3.15 - abs(x), 2.65 - abs(y))
            d = .16 + .80 * exp(-e / .30) + .75 * exp(-((x - 2.0) ** 2 + (y - 1.3) ** 2) / 1.5) + .32 * exp(-((x - .3) ** 2 + (y + 2.2) ** 2) / .5)
            d *= .55 + .9 * max(0, .5 + noise.noise(V((x * 1.5, y * 1.5, 2))))
            if rng.random() < d:
                return x, y
    for i in range(1500):
        x, y = spot(); h, n = up(x, y)
        fall(lv, rng, h, n, rng.choice((.050, .065, .080, .095)), rng.uniform(0, .006))
    for i in range(60):
        x, y = spot(); twig(tw, rng, up(x, y)[0], rng.uniform(.08, .36), rng.uniform(.0016, .0034))
    flatm = lambda x, y, a=.10: Matrix.Translation(up(x, y)[0] + V((0, 0, .006))) @ Euler((rng.gauss(0, a), rng.gauss(0, a), rng.uniform(0, 6.28))).to_matrix().to_4x4()
    sh = lambda: dict(tv=max(0, min(1, rng.gauss(.45, .2))), moss=rng.uniform(.1, .5))
    for i in range(34):                                                                      # tiles that slid off the heap to the middle of the room
        a, r = rng.uniform(pi * .95, pi * 1.62), 1.15 + abs(rng.gauss(0, .75))
        x, y = 2.2 + r * cos(a), 1.7 + r * sin(a)
        if -3 < x < 3 and -2.4 < y < 2.4:
            if i % 4 == 0:
                piece(bufs, dict(k='tile', seed=3000 + i, broken=1.0 if i % 8 else 0.0, **sh()), flatm(x, y, .05) @ Matrix.Translation(V((0, 0, .018))))
            else:
                piece(bufs, dict(k='shard', seed=3000 + i, size=rng.uniform(.06, .17), **sh()), flatm(x, y))
    for i in range(26):
        x, y = spot(); piece(bufs, dict(k='shard', seed=3100 + i, size=rng.uniform(.035, .09), **sh()), flatm(x, y))
    for i in range(70):                                                                      # plaster and wall earth under the bare places
        w = rng.randrange(4); t = rng.uniform(-1, 1); o = abs(rng.gauss(0, .16)) + .09
        x, y = ((t * 2.9, 2.62 - o), (t * 2.9, -2.62 + o), (3.12 - o, t * 2.4), (-3.12 + o, t * 2.4))[w]
        if w == 1 and abs(x) < .7:
            continue
        if i % 3:
            piece(bufs, dict(k='flake', seed=3200 + i, size=rng.uniform(.03, .12), tv=rng.uniform(.3, .8), moss=.2), flatm(x, y))
        else:
            s = rng.uniform(.012, .045); piece(bufs, dict(k='mud', seed=3200 + i, size=(s * 1.3, s, s * .7), tv=rng.random(), moss=0.0, boxy=.3), flatm(x, y) @ Matrix.Translation(V((0, 0, s * .4))))
    lit = [l.obj(f'Leaves{i}', M['leaf'], 28) for i, l in enumerate(lv)] + [tw.obj('Twigs', M['twig'], 0)] + [bufs[n].obj(n, M[n], 35) for n in ('tile', 'lime', 'mud')]
    for o in gs + lit:
        for v in o.data.vertices:
            v.co.z = max(0, v.co.z)
    return flat(gs + lit, name_zh='荒廢的地面：泥地、落葉、碎瓦', note='整片地面左右兩張：踩實的泥地，破洞下面又濕又綠；一千多片枯葉往牆腳和瓦堆邊聚，走道上比較少；牆下有掉下來的灰泥片和土塊。', info=dict(double_sided=True), boxes=None, atlas=2048, groups={'GroundL': gs[:1], 'GroundR': gs[1:], 'Litter': lit}, origin='房間中心，貼地',
                close=[((-.4, -2.2, 1.6), (1.3, .6, 0)), ((.2, -.9, .8), (1.2, .3, 0))])


# ------------------------------------------------------------------ the stool
def stool_parts(M, cracked=True):
    b, obs = K.buf(), []
    T = lambda n, pts, w, h, s, tv=.5, **k: obs.append(K.timber(n, M['wood'], pts, w, h, seed=s, tv=tv, **{**dict(ch=.006, seg=.10, rough=.003, corner=2), **k}))
    T('Seat', [(-.265, .006, .425), (-.09, .004, .419), (.09, .004, .419), (.265, .006, .426)], .205, .050, 3, .55, ch=.011, rough=.005)
    foot = {}
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        t_, f_ = V((sx * .165, sy * .055, .405)), V((sx * .232, sy * .112, .0))
        foot[i] = (t_, f_)
        if cracked and i == 1:                                                                # this one has split at the foot
            k = t_.lerp(f_, .74)
            T(f'Leg{i}', [t_, k], .040, .036, 20 + i, .45, up=V((0, 1, 0)), caps=(False, False))
            RF.torn(b, k, f_ - t_, (0, 1, 0), .040, .036, 9, (.06, .125), 2, 2, tv=.5)
        else:
            T(f'Leg{i}', [t_, t_.lerp(f_, .5) + V((.002, 0, 0)), f_], .040, .036, 20 + i, .40 + .08 * i, up=V((0, 1, 0)))
    at = lambda i, z: foot[i][0].lerp(foot[i][1], (.405 - z) / .405)
    for i, j, z in ((0, 3, .17), (1, 2, .18)):
        T(f'Side{i}', [at(i, z), at(j, z)], .030, .022, 40 + i, .5)
    T('Long', [(at(0, .175) + at(3, .175)) / 2, (at(1, .185) + at(2, .185)) / 2], .028, .024, 45, .6)
    if b.f:
        obs.append(P.outward(b.obj('Torn', M['torn'], 30)))
    return obs


def stool(toppled=False):
    M = dict(wood=MM.wood('StoolWood', base=(.190, .150, .112), foot=0.0, weather=.75, checks=1.0, along=.9, across=.34, grime=.5), torn=MM.wood('TornWood', base=(.230, .168, .110), foot=None, weather=.35, checks=.6, along=.5, across=.25))
    obs = stool_parts(M)
    if toppled:
        R = Matrix.Rotation(-pi / 2 - .24, 4, 'X')
        for o in obs:
            o.data.transform(R)
        lo = min(v.co.z for o in obs for v in o.data.vertices)
        ys = [v.co.y for o in obs for v in o.data.vertices]
        for o in obs:
            o.data.transform(Matrix.Translation(V((0, -(min(ys) + max(ys)) / 2, -lo))))
    return flat(obs, name_zh='翻倒的舊木凳' if toppled else '舊木凳', note='外撇四腳的鄉下木凳，凳面一塊厚板，四腳橫檔榫接，一隻腳從下面裂開；灰白風化。' + ('倒在地上，只在荒廢版。' if toppled else '扶正了，只在打掃版。'), info={}, atlas=1024, boxes=[(-.27, -.22, 0, .27, .22, .25)] if toppled else [(-.27, -.12, 0, .27, .12, .45)], reference='art/references/QN06/props-three-view-cand-1.png')


# ------------------------------------------------------------------ cobwebs
def web(seed, A, B, sag, n=26, strands=14, name='牆角的蜘蛛網', dust=1.0):
    """Old webs, heavy with dust: threads from the line A to the line B, hanging in the middle, short ones between, loose strands below."""
    rng = random.Random(seed); b = K.buf()
    at = lambda L, t: V(L[0]).lerp(V(L[1]), t)
    T = []
    for i in range(n):
        t = ((i + .5) / n) ** .8; a, c = at(A, max(0, min(1, t + rng.gauss(0, .05)))), at(B, max(0, min(1, t + rng.gauss(0, .07))))
        ln = (c - a).length; s_ = sag * ln * rng.uniform(.5, 1.25); m = 8
        pts = [a.lerp(c, j / m) + V((rng.gauss(0, .004), rng.gauss(0, .004), -4 * s_ * (j / m) * (1 - j / m))) for j in range(m + 1)]
        T.append(pts)
        r = rng.uniform(.0007, .0015) * dust
        P.tube(b, pts, lambda t, r=r: r * (1 + .5 * sin(9 * t)), 3, rng.random())
    for i in range(n * 3):
        k = rng.randrange(n - 1); j = rng.randrange(1, 8); q = T[k][j]; e = T[min(n - 1, k + rng.choice((1, 1, 2)))][max(1, min(7, j + rng.choice((-1, 0, 1))))]
        mid = q.lerp(e, .5) - V((0, 0, .12 * (q - e).length)); P.tube(b, [q, mid, e], lambda t: .0007 * dust, 3, rng.random())
    for i in range(strands):
        k = rng.randrange(n); q = T[k][rng.randrange(1, 8)]; l = rng.uniform(.05, .32); d = V((rng.gauss(0, .12), rng.gauss(0, .12), -1))
        pts = [q + d * l * j / 5 + V((rng.gauss(0, .004), rng.gauss(0, .004), 0)) for j in range(6)]
        P.tube(b, pts, lambda t: .0008 * dust + .0022 * dust * max(0, sin(t * 7 + i)) ** 6, 3, rng.random())
    o = b.obj('Web', MM.skin('WebDust', (.350, .325, .285), (.210, .190, .160), .5, 60., 0., .95, .0002, 0.0, None), 0)
    lo = min(v.co.z for v in o.data.vertices); hi = max(v.co.z for v in o.data.vertices)
    o.data.transform(Matrix.Translation(V((0, 0, -lo)))); o['ao_min'] = .8
    return dict(name_zh=name, note='沾滿灰的舊網：一條條垂下的絲、中間的短絲和吊著的灰串，是細線做的，不是貼片。', origin='最低的一條絲；info 的 hang_m 是最高的掛點', reference=REF, groups={'Main': [o]}, atlas={'Main': 512}, ao_floor={'Main': .6}, boxes=None, hung=True,
                info=dict(hang_m=round(hi - lo, 4), origin_x_centre_m=round((min(v.co.x for v in o.data.vertices) + max(v.co.x for v in o.data.vertices)) / 2, 4)))


ITEMS = dict(Cobweb_A=lambda: web(5, ((.02, -.95, 1.05), (.02, -.05, .10)), ((.80, -.02, 1.0), (.10, -.02, .05)), .16),
             Cobweb_B=lambda: web(9, ((.0, -.62, .55), (.0, .10, .62)), ((1.02, -.35, .95), (1.02, .25, .70)), .24, 24, 20, '樑下的蜘蛛網'),
             TileHeap=tile_heap, FallenRafters=fallen_rafters, FloorLitter=floor_litter, Stool_Toppled=lambda: stool(True))
