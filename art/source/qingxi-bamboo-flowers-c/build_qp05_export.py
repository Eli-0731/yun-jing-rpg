"""Second half of build_qp05.py -- export: three 2048 atlases (Stack: the firewood; Frame: posts, beams, press
poles and the two fallen logs; Roof: boards and ropes), LODs, collision, files.

Pixel blocks come from three things, all dealt with here. Wood grain that runs at a slant to the texel grid: every pole,
board and rope is laid out as a straight strip along its grain (lay_flat). Space given to what nobody sees: every island is
scaled by how much of it can be seen from outside (rays against the finished piece). Empty sheet: qp_pack.py fits the
islands by their real outline.
Faces of the pile that cannot be seen from anywhere outside (log lying on log) are taken out before the unwrap; they stay
in the scene as a separate object while the maps are baked, so the baked shade is that of the full pile. check_views()
then compares first hits of rays from outside before and after: same surface, never the back of a face.
"""
from pathlib import Path
import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import qp_common as C
import qp_pack as K
from build_qp_export import drop_uv_except

ASSET = 'QP05_Board_A'
SIZE = 2048
SHEETS = int(os.environ.get('QP05_SHEETS', 3))   # 2: Stack + Frame; 3: boards and ropes get a sheet of their own (Roof)
CRISP = {'Stack': 0.75, 'Frame': 0.0, 'Roof': 0.0}   # a little unsharp mask on the sawn ends only
AIM, CLEAR = (1.0, 0.34, 1.45), (1.37, 0.70, 1.85)   # half width, half depth, height rays aim at; and that no eye stands in
SAWN_FRONT = True                                # the logs show their sawn ends to the front (False: they lie along the wall)
OUT = C.REPO_ROOT / f'art/exports/qingxi-bamboo-flowers-c/QP05/{ASSET}'
PREV = C.REPO_ROOT / 'art/previews/qingxi-bamboo-flowers-c/QP05'
CACHE = C.TOOLING_ROOT / f'bake-cache/qingxi-bamboo-flowers-c/QP05/{ASSET}'


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


def directions(n=110):
    """Where players and cameras look from: all round, from slightly below level up to steep; (vector to the eye, weight)."""
    out, g = [], math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = -0.08 + 1.0 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1 - z * z))
        out.append(Vector((math.cos(g * i) * r, math.sin(g * i) * r, z)))
    return out


def seen(objs):
    """Per object: how freely each face is seen, 0 (buried) to 1."""
    vs, fs = [], []
    for o in objs:
        b = len(vs)
        vs += [v.co.copy() for v in o.data.vertices]
        fs += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    lo = min(v.z for v in vs)
    g = len(vs)
    vs += [Vector((x, y, lo - 0.001)) for x, y in ((-9, -9), (9, -9), (9, 9), (-9, 9))]
    fs.append((g, g + 1, g + 2, g + 3))
    t = BVHTree.FromPolygons(vs, fs, epsilon=0.0)
    D, out = directions(), []
    for o in objs:
        a = np.zeros(len(o.data.polygons), np.float32)
        for p in o.data.polygons:
            n, c, s, m = p.normal, p.center + p.normal * 0.0008, 0.0, 0.0
            for d in D:
                k = n.dot(d)
                if k > 0.12:
                    m += k
                    if t.ray_cast(c, d, 6.0)[0] is None:
                        s += k
            a[p.index] = s / m if m else 0.0
        out.append(a)
    return out


def world_tree(objs):
    vs, fs = [], []
    for o in objs:
        b = len(vs)
        vs += [v.co.copy() for v in o.data.vertices]
        fs += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs, epsilon=0.0)


def outside_rays(n, seed):
    """Rays towards the piece from eyes all round it, 0.35 m to 6 m away (also a little from below, in case it stands on
    a step)."""
    rnd = np.random.default_rng(seed)
    left = n
    while left > 0:
        m = 200000
        a, z, d = rnd.uniform(0, 2 * math.pi, m), rnd.uniform(-0.45, 1.0, m), 0.5 + 5.5 * rnd.random(m) ** 2
        c = np.sqrt(1 - z * z)
        aim = np.stack([rnd.uniform(-AIM[0], AIM[0], m), rnd.uniform(-AIM[1], AIM[1], m), rnd.uniform(0.0, AIM[2], m)], 1)
        dr = -np.stack([np.cos(a) * c, np.sin(a) * c, z], 1)
        eye = aim - dr * d[:, None]
        ok = (np.abs(eye[:, 0]) > CLEAR[0]) | (np.abs(eye[:, 1]) > CLEAR[1]) | (eye[:, 2] > CLEAR[2])
        for e, q in zip(eye[ok][:left].tolist(), dr[ok][:left].tolist()):
            yield e, q
        left -= int(ok.sum())


def split_buried(stack, others, n_rays=9000000):
    """Move the faces of `stack` nobody can see into an object of their own ('Buried'). A face stays when one of n_rays
    rays from outside hits it, or when it shares an edge with a face that stays."""
    me = stack.data
    t = world_tree([stack] + others)
    n = len(me.polygons)
    keep = np.zeros(n, bool)
    first = 0
    for j, (eye, d) in enumerate(outside_rays(n_rays, 1)):
        i = t.ray_cast(eye, d, 12.0)[2]
        if i is not None and i < n:
            keep[i] = True
        if j == n_rays // 2:
            first = int(keep.sum())
    second = int(keep.sum())
    ed = {}
    for p in me.polygons:
        for k in p.edge_keys:
            ed.setdefault(k, []).append(p.index)
    grown = keep.copy()
    for fs in ed.values():
        if any(keep[f] for f in fs):
            grown[fs] = True
    bur = stack.copy(); bur.data = me.copy(); bur.name = bur.data.name = 'Buried'
    bpy.context.scene.collection.objects.link(bur)
    for o, drop in ((stack, ~grown), (bur, grown)):
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(drop)[0]], context='FACES')
        bm.to_mesh(o.data); bm.free(); o.data.update()
    fact = {'faces': n, 'hit_by_half_the_rays': first, 'hit': second, 'kept': int(grown.sum()), 'tris_removed': C.tri_count(bur)}
    print('QP05_BURIED', json.dumps(fact))
    return bur, fact


def check_views(full, trimmed, n=2000000):
    """Rays from outside against the full and the trimmed piece."""
    a, b, moved, back = world_tree(full), world_tree(trimmed), 0, 0
    for eye, d in outside_rays(n, 2):
        p, _, _, l = a.ray_cast(eye, d, 12.0)
        q, m, _, k = b.ray_cast(eye, d, 12.0)
        d = Vector(d)
        moved += (p is None) != (q is None) or (p is not None and abs(l - k) > 1e-5)
        back += q is not None and m.dot(d) > 0
    rep = {'rays': n, 'first_hit_changed': moved, 'back_of_a_face_hit': back}
    print('QP05_VIEWS', json.dumps(rep))
    return rep


def islands(me, uvname):
    """Island index per polygon (faces joined through shared UV corners)."""
    n = len(me.loops)
    uv = np.empty(n * 2, np.float32); me.uv_layers[uvname].data.foreach_get('uv', uv)
    vi = np.empty(n, np.int64); me.loops.foreach_get('vertex_index', vi)
    q = np.round(uv.reshape(-1, 2) * 1e5).astype(np.int64)
    key = np.unique(np.stack([vi, q[:, 0], q[:, 1]], 1), axis=0, return_inverse=True)[1].ravel()
    par = list(range(int(key.max()) + 1))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    st = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', st)
    ct = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', ct)
    for s, c in zip(st, ct):
        r = find(int(key[s]))
        for j in range(s + 1, s + c):
            par[find(int(key[j]))] = r
    lab = np.array([find(int(key[s])) for s in st])
    return np.unique(lab, return_inverse=True)[1].ravel(), st, ct


def lay_flat(o):
    """Give one still separate part the UV layer BakeUV as clean strips, before the parts are joined: u along the grain,
    v across it, in metres. Straight strips lie square on the texel grid (grain crossing it at a slant looks like stairs),
    pack closely and need one seam instead of dozens. Returns nothing; sawn ends of logs are left for smart_project."""
    me = o.data
    n = len(me.loops)
    g = np.empty(n * 2, np.float32); me.uv_layers['GrainUV'].data.foreach_get('uv', g); g = g.reshape(-1, 2).astype(np.float64)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    vi = np.empty(n, np.int64); me.loops.foreach_get('vertex_index', vi)
    ct = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', ct)
    st = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', st)
    mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
    mats = [m.name.split('.')[0] for m in me.materials]
    kind = o.name.split('_')[0]
    uv, grp = g.copy(), np.zeros(len(me.polygons), np.int64)

    def flat(faces):   # onto the plane of these faces
        nn = Vector(np.sum([np.array(me.polygons[f].normal) * me.polygons[f].area for f in faces], 0)).normalized()
        a = (Vector((0, 0, 1)) if abs(nn.z) < 0.9 else Vector((1, 0, 0))).cross(nn).normalized(); b = nn.cross(a)
        for f in faces:
            for l in range(st[f], st[f] + ct[f]):
                uv[l] = co[vi[l]] @ np.array(a), co[vi[l]] @ np.array(b)
    if kind in ('Board', 'Flake'):   # upper side, lower side, and the rim as a ribbon
        rim = np.nonzero(ct == 4)[0]
        m = rim[0] // 2
        assert (np.diff(rim) == 1).all() and rim[0] == 2 * m, o.name
        grp[m:2 * m], grp[rim] = 1, 2
        x, whole = 0.0, sum(np.linalg.norm(co[vi[st[f] + 1]] - co[vi[st[f]]]) for f in rim)
        for f in rim:
            a, b, c, d = range(st[f], st[f] + 4)
            grp[f] = 3 if x > whole / 2 else 2   # in two lengths, or the ribbon would be the longest strip on the sheet
            w = np.linalg.norm(co[vi[b]] - co[vi[a]])
            h0, h1 = np.linalg.norm(co[vi[d]] - co[vi[a]]), np.linalg.norm(co[vi[c]] - co[vi[b]])
            uv[a], uv[b], uv[c], uv[d] = (x, 0.0), (x + w, 0.0), (x + w, h1), (x, h0)
            x += w
    elif mats and mats[0] == 'M_QP_Rope':
        caps = np.nonzero(ct == 3)[0]
        side = np.repeat(ct == 4, ct)
        # the twist scan's units back to metres
        L = [(st[f], st[f] + 1, st[f] + 2) for f in np.nonzero(ct == 4)[0]]
        A = np.array(L)
        du = np.abs(g[A[:, 2], 0] - g[A[:, 1], 0]).sum(); dv = np.abs(g[A[:, 1], 1] - g[A[:, 0], 1]).sum()
        uv[side, 0] *= np.linalg.norm(co[vi[A[:, 2]]] - co[vi[A[:, 1]]], axis=1).sum() / du
        uv[side, 1] *= np.linalg.norm(co[vi[A[:, 1]]] - co[vi[A[:, 0]]], axis=1).sum() / dv
        half = len(caps) // 2
        for j, fs in enumerate((caps[:half], caps[half:])):
            if len(fs):
                flat(fs); grp[fs] = 1 + j
    elif kind not in ('Log', 'Fallen'):   # poles: the round side, and each end face
        e = [i for i, m in enumerate(mats) if m == 'M_QP_WoodEnd']
        fs = np.nonzero(np.isin(mi, e))[0]
        half = len(fs) // 2
        for j, q in enumerate((fs[:half], fs[half:])):
            if len(q):
                flat(q); grp[q] = 1 + j
    # parts and groups must not touch in UV space, or they would count as one island
    lg = np.repeat(grp, ct)
    for j in range(int(grp.max()) + 1):
        m = lg == j
        if m.any():
            uv[m] -= uv[m].min(0)
            uv[m, 1] += 4.0 * j
    me.uv_layers.new(name='BakeUV')
    me.uv_layers['BakeUV'].data.foreach_set('uv', uv.astype(np.float32).ravel())
    a = me.attributes.new('grp', 'INT', 'FACE')
    a.data.foreach_set('value', grp.astype(np.int32))


def kind_of(o):
    n = o.name.split('_')[0]
    return {'Lash': 'rope', 'Strap': 'rope', 'Cinch': 'rope', 'Flake': 'fallen', 'Fallen': 'fallen', 'Log': 'kindling' if o.name.startswith('Log_K') else 'log'}.get(n, n.lower())


def density(objs, kinds):
    """Texels per metre by kind of part, over the faces that stand open to view, and their area."""
    got = {}
    for o, v in objs:
        me = o.data
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['BakeUV'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2).astype(np.float64)
        part = np.empty(len(me.polygons), np.int32); me.attributes['part'].data.foreach_get('value', part)
        names = [m.name.split('.')[0] for m in me.materials]
        for p in me.polygons:
            q = uv[p.loop_start:p.loop_start + p.loop_total]
            k = kinds[part[p.index]]
            if k in ('log', 'fallen'):
                k += {'M_QP_WoodEnd': '_end', 'M_QP_Bark': '_bark', 'M_QP_BarkPine': '_bark'}.get(names[p.material_index], '_split')
            how = 'open' if v[p.index] > 0.25 else 'partly' if v[p.index] > 0.02 else 'hidden'
            g = got.setdefault(k, {}).setdefault(how, [0.0, 0.0])
            g[0] += abs(np.dot(q[:, 0], np.roll(q[:, 1], -1)) - np.dot(q[:, 1], np.roll(q[:, 0], -1))) / 2
            g[1] += p.area
    rep = {k: {h: {'px_per_m': round(SIZE * math.sqrt(u / a)), 'area_m2': round(a, 2)} for h, (u, a) in g.items()} for k, g in sorted(got.items())}
    for k, g in rep.items():
        print('QP05_DENSITY', k, json.dumps(g))
    return rep


def number(objs):
    """Remember per face which part it came from, so that visibility cuts stay inside one part."""
    for i, o in enumerate(objs):
        a = o.data.attributes.new('part', 'INT', 'FACE')
        a.data.foreach_set('value', np.full(len(o.data.polygons), i, np.int32))


def shown(me, v, key, least_v, grow):
    """Per face: does anybody see it (more freely than least_v)? Optionally grown by one ring of faces; specks of either
    kind join what surrounds them."""
    ed = {}
    for p in me.polygons:
        for k in p.edge_keys:
            ed.setdefault(k, []).append(p.index)
    nb = [[] for _ in me.polygons]
    for fs in ed.values():
        for a in fs:
            nb[a] += [b for b in fs if b != a and key[a] == key[b]]
    on = v > least_v
    if grow:
        on = np.array([on[i] or any(on[j] for j in nb[i]) for i in range(len(v))])
    ar = np.empty(len(v), np.float32); me.polygons.foreach_get('area', ar)
    done = np.zeros(len(v), bool)
    for want, least in ((False, 0.0030), (True, 0.0004)):
        done[:] = False
        for i in range(len(v)):
            if done[i] or on[i] != want:
                continue
            todo, comp, edge = [i], [], False
            done[i] = True
            while todo:
                a = todo.pop(); comp.append(a)
                for b in nb[a]:
                    if on[b] != want:
                        edge = True
                    elif not done[b]:
                        done[b] = True; todo.append(b)
            if edge and ar[comp].sum() < least:
                on[comp] = not want
    return on


def unwrap(objs, vis):
    """BakeUV holds metric strips (lay_flat). Cut them where the visible part ends, unwrap the sawn log ends, size every
    island by how well it is seen, pack."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers['BakeUV']
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    info = []
    for o, v in zip(objs, vis):
        me = o.data
        np_ = len(me.polygons)
        names = [m.name.split('.')[0] for m in me.materials]
        mi = np.empty(np_, np.int32); me.polygons.foreach_get('material_index', mi)
        ct = np.empty(np_, np.int64); me.polygons.foreach_get('loop_total', ct)
        c = np.empty(np_ * 3, np.float32); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3)
        nr = np.empty(np_ * 3, np.float32); me.polygons.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
        part = np.empty(np_, np.int32); me.attributes['part'].data.foreach_get('value', part)
        grp = np.empty(np_, np.int32); me.attributes['grp'].data.foreach_get('value', grp)
        end = np.isin(mi, [i for i, m in enumerate(names) if m == 'M_QP_WoodEnd'])
        logs = o.name == 'Stack' or '_Detail_' in o.name
        front = (o.name == 'Stack' and SAWN_FRONT) & (c[:, 1] < -0.205) & (np.abs(nr[:, 1]) < 0.6) & ~end   # the first 7 cm of the logs' sides
        on = shown(me, v, part.astype(np.int64) * 16 + grp * 4 + front * 2 + end, 0.012 if logs else 0.02, not logs)   # a log's side seen from one narrow angle still shows
        cls = grp.astype(np.int64) * 4 + front * 2 + on
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['BakeUV'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2).astype(np.float64)
        uv[:, 0] += np.repeat(cls * 2.5, ct)
        me.uv_layers['BakeUV'].data.foreach_set('uv', uv.astype(np.float32).ravel())
        me.vertices.foreach_set('select', np.zeros(len(me.vertices), bool)); me.edges.foreach_set('select', np.zeros(len(me.edges), bool))
        me.polygons.foreach_set('select', end & logs)
        me.update()
        info.append((names, mi, end, front, on, nr, logs))
    if any((f[2] & f[6]).any() for f in info):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(62.0), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    stat = []
    for o, v, (names, mi, end, front, on, nr, logs) in zip(objs, vis, info):
        me = o.data
        lab, st, ct = islands(me, 'BakeUV')
        k = int(lab.max()) + 1
        ar = np.empty(len(me.polygons), np.float32); me.polygons.foreach_get('area', ar)
        A = np.bincount(lab, ar, k) + 1e-12
        # the freest quarter of an island decides, so a side that only peeps out still gets its pixels
        w, run = np.zeros(k), np.zeros(k)
        for f in np.lexsort((-v, lab)):
            i = lab[f]
            if run[i] < 0.25 * A[i]:
                run[i] += ar[f]
                w[i] += v[f] * ar[f]
        w /= np.maximum(run, 1e-12)

        def mostly(m):
            return np.bincount(lab, ar * m, k) / A > 0.5
        f = np.clip(w / 0.45, 0, 1) ** 0.7
        fy = np.bincount(lab, ar * nr[:, 1], k) / A
        rope = mostly(np.isin(mi, [i for i, n in enumerate(names) if n == 'M_QP_Rope']))
        if logs and not SAWN_FRONT:   # the long sides face the front, the sawn ends the two sides
            s = np.where(mostly(on), 0.12 + 0.83 * f, 0.06)
            s = np.where(mostly(on) & (fy > 0.45), 0.40 * s, s)          # the back stands against a wall
            s = np.where(mostly(end), 0.10 + 0.86 * f, s)
            torn = mostly(np.isin(mi, [i for i, n in enumerate(names) if n == 'M_QP_WoodSplitTorn']))
            s = np.where(torn & mostly(on) & (fy < -0.30), 1.70, s)     # few faces, and the lips of their flakes are 1-2 mm wide
        elif logs:
            s = np.where(mostly(on), 0.12 + 0.56 * f, 0.06)
            s = np.where(mostly(front), 0.42 + 0.38 * f, s)
            s = np.where(mostly(end), 0.10 + 0.80 * f, s)
            s = np.where(mostly(end) & (fy < -0.80) & (w > 0.12), 1.16, s)
            s = np.where(mostly(end) & (fy > 0.80) & (w > 0.12), 0.40, s)   # the back stands against a wall
        else:
            s = np.where(mostly(on), 0.55 + 0.45 * f, 0.16)
            s = np.where(rope, np.where(mostly(on), 1.10, 0.35), s)
        uv = np.empty(len(me.loops) * 2, np.float32); d = me.uv_layers['BakeUV'].data; d.foreach_get('uv', uv); uv = uv.reshape(-1, 2).astype(np.float64)
        ll = np.repeat(lab, ct)   # polygons store their loops in order
        x, y = uv[:, 0], uv[:, 1]
        nx = np.arange(len(x)) + 1
        last = st + ct - 1
        nx[last] = st
        ua = np.abs(np.add.reduceat(x * y[nx] - x[nx] * y, st)) / 2
        s = s * np.sqrt(A / np.maximum(np.bincount(lab, ua, k), 1e-12))   # every island to its true size first
        cx = np.stack([np.bincount(ll, x, k), np.bincount(ll, y, k)], 1) / np.bincount(ll, minlength=k)[:, None]
        uv = cx[ll] + (uv - cx[ll]) * s[ll][:, None]
        d.foreach_set('uv', uv.astype(np.float32).ravel())
        stat.append((k, lab, ar, st, nx))
    shapes, corner, owner = [], [], []
    for o, (k, lab, ar, st, nx) in zip(objs, stat):
        me = o.data
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['BakeUV'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2).astype(np.float64)
        me.calc_loop_triangles()
        tl = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
        tp = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('polygon_index', tp)
        od = np.argsort(lab[tp], kind='stable')
        own = np.split(uv[tl.reshape(-1, 3)][od], np.flatnonzero(np.diff(lab[tp][od])) + 1)
        owner.append((len(shapes), uv))
        shapes += own
        corner += [q.reshape(-1, 2).min(0) for q in own]
    scale, place = K.pack(shapes, SIZE)
    for o, (k, lab, ar, st, nx), (base, uv) in zip(objs, stat, owner):
        ll = np.repeat(lab, np.append(np.diff(st), len(uv) - st[-1]))
        od = np.argsort(ll, kind='stable')
        for i, q in enumerate(np.split(od, np.flatnonzero(np.diff(ll[od])) + 1)):
            uv[q] = K.put(uv[q], corner[base + i], scale, place[base + i], SIZE)
        o.data.uv_layers['BakeUV'].data.foreach_set('uv', uv.astype(np.float32).ravel())
    rep, cover = {}, np.zeros((SIZE, SIZE), np.uint8)
    for o, (k, lab, ar, st, nx) in zip(objs, stat):
        me = o.data
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['BakeUV'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2).astype(np.float64)
        assert uv.min() > -1e-4 and uv.max() < 1 + 1e-4, f'{o.name}: BakeUV outside 0-1'
        ua = np.abs(np.add.reduceat(uv[:, 0] * uv[nx, 1] - uv[nx, 0] * uv[:, 1], st)) / 2
        me.calc_loop_triangles()
        for t in me.loop_triangles:   # texel centres strictly inside each triangle: more than one owner means overlap
            a, b, c = uv[list(t.loops)] * SIZE - 0.5
            x0, y0 = np.maximum(np.ceil(np.minimum(np.minimum(a, b), c)), 0).astype(int); x1, y1 = np.minimum(np.floor(np.maximum(np.maximum(a, b), c)), SIZE - 1).astype(int)
            if x1 < x0 or y1 < y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            e = [(q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0]) for p, q in ((a, b), (b, c), (c, a))]
            m = ((e[0] > 1e-3) & (e[1] > 1e-3) & (e[2] > 1e-3)) | ((e[0] < -1e-3) & (e[1] < -1e-3) & (e[2] < -1e-3))
            cover[y0:y1 + 1, x0:x1 + 1] += m.astype(np.uint8)
        rep[o.name] = {'islands': k, 'atlas_used': round(float(ua.sum()), 3)}
    rep['overlapping_texels'] = int((cover > 1).sum())
    if os.environ.get('QP05_STOP') == 'uv':
        np.save(CACHE / f'cover_{objs[0].name}.npy', cover)
        bpy.ops.wm.save_as_mainfile(filepath=str(CACHE / f'uv_{objs[0].name}.blend'), copy=True)
    print('QP05_UV', json.dumps(rep))
    return rep


def crisp(path, amount=0.75):
    """Give the baked colour back the edge a texel-wide average takes away (unsharp mask, 3 x 3)."""
    im = bpy.data.images.load(str(path))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    c = a[:, :, :3]
    p = np.pad(c, ((1, 1), (1, 1), (0, 0)), 'edge')
    p = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    p = (p[:, :-2] + 2 * p[:, 1:-1] + p[:, 2:]) / 4
    a[:, :, :3] = np.clip(c + amount * np.clip(c - p, -0.10, 0.10), 0, 1)
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw, im.file_format = str(path), 'PNG'
    im.save()
    bpy.data.images.remove(im)


def collision(parent):
    """One mesh of two closed blocks: the body between the posts, and the sloping roof with its overhang."""
    from build_qp05 import SLOPE, ZF, ZB
    bm = bmesh.new()
    zf, zb = ZF + 0.03, ZB + 0.03
    for pts in ([(-0.93, -0.32), (0.93, -0.32), (0.93, 0.32), (-0.93, 0.32)],):
        lo = [bm.verts.new((x, y, 0.0)) for x, y in pts]
        hi = [bm.verts.new((x, y, (zf + zb) / 2 + y * math.tan(SLOPE) - 0.001)) for x, y in pts]
        bm.faces.new(lo[::-1]); bm.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    pts = [(-1.0, -0.345), (1.0, -0.345), (1.0, 0.345), (-1.0, 0.345)]
    a = [bm.verts.new((x, y, (zf + zb) / 2 + y * math.tan(SLOPE))) for x, y in pts]
    b = [bm.verts.new((x, y, (zf + zb) / 2 + y * math.tan(SLOPE) + 0.075)) for x, y in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f'{ASSET}_Collision')
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(f'{ASSET}_Collision', me)
    bpy.context.scene.collection.objects.link(o)
    o.display_type, o.parent = 'WIRE', parent
    return o


def run(body, detail, facts):
    scene = bpy.context.scene
    for o in body + detail:
        assert not o.modifiers and o.matrix_world.is_identity, o.name
    for o in body + detail:
        lay_flat(o)
    number(body + detail)
    kinds = [kind_of(o) for o in body + detail]
    groups = {}
    for o in body:
        g = 'Stack' if o.name.startswith('Log_') else 'Roof' if SHEETS == 3 and kind_of(o) in ('board', 'rope') else 'Frame'
        groups.setdefault(g, []).append(o)
    stack = join(groups.pop('Stack'), 'Stack')
    frames = {g: join(l, g) for g, l in groups.items()}
    det = join(detail, f'{ASSET}_Detail_Fallen_LOD0')
    fr = list(frames.values())
    full_tris = C.tri_count(stack) + sum(C.tri_count(o) for o in fr)
    buried, cut = split_buried(stack, fr)
    views = check_views([stack, buried] + fr, [stack] + fr)
    vis = seen([stack, det, buried] + fr)
    CACHE.mkdir(parents=True, exist_ok=True)
    view = dict(az_deg=-20, el_deg=12, dist_mult=0.42, lens=50, res=(1100, 900))
    a, b = CACHE / 'pre.png', CACHE / 'post.png'
    atlases = [('Stack', [stack], [vis[0]])] + [(g, [o], [v]) for (g, o), v in zip(frames.items(), vis[3:])]
    home = next(t for t in atlases if t[0] == ('Frame' if SHEETS == 3 else 'Stack'))   # the two fallen logs go where there is room
    home[1].append(det); home[2].append(vis[1])
    rep = {tag: unwrap(objs, v) for tag, objs, v in atlases}
    dens = density([(o, v) for _, objs, vs in atlases for o, v in zip(objs, vs)], kinds)
    if os.environ.get('QP05_STOP') == 'uv':
        return
    C.render_quick_view([stack, det, buried] + fr, a, **view)
    tex, mats = {}, {}
    for tag, objs, _ in atlases:
        t = C.bake_pbr_atlas(objs, CACHE, prefix=f'{ASSET}_{tag}', size=SIZE, samples=24, ao_samples=64, margin=6)
        if CRISP[tag]:
            crisp(t['Albedo'], CRISP[tag])
        tex.update({f'{tag}_{k}': v for k, v in t.items()})
        mats[tag] = C.make_baked_pbr_material(f'M_{ASSET}_{tag}', t)
    for tag, objs, _ in atlases:
        for o in objs:
            drop_uv_except(o, 'BakeUV')
            o.data.materials.clear()
            o.data.materials.append(mats[tag])
            o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), np.int32))
            for n in ('tone', 'age', 'crk', 'lift', 'pw', 'cut', 'gz', 'wind', 'phase', 'shade', 'yel', 'nr', 'part', 'grp'):
                if n in o.data.attributes:
                    o.data.attributes.remove(o.data.attributes[n])
    bpy.data.objects.remove(buried, do_unlink=True)
    main = join([stack] + fr, f'{ASSET}_LOD0')
    C.render_quick_view([main, det], b, **view)
    C.stitch_side_by_side([a, b], PREV / f'{ASSET}_pre_vs_post_bake.png', target_h=900)

    root = bpy.data.objects.new(ASSET, None)
    scene.collection.objects.link(root)
    main.parent = det.parent = root
    l1, l2 = C.make_decimated_lod(main, f'{ASSET}_LOD1', 0.50, parent=root), C.make_decimated_lod(main, f'{ASSET}_LOD2', 0.15, parent=root)
    dl = [C.make_decimated_lod(det, f'{ASSET}_Detail_Fallen_LOD{i}', r, parent=root) for i, r in ((1, 0.50), (2, 0.15))]
    col = collision(root)
    shots = []
    for i, (m, d) in enumerate(((main, det), (l1, dl[0]), (l2, dl[1]))):
        shots.append(CACHE / f'lod{i}.png')
        C.render_quick_view([m, d], shots[-1], az_deg=-30, el_deg=18, dist_mult=1.25, lens=50, res=(1100, 850))
    C.stitch_side_by_side(shots[:2], PREV / f'{ASSET}_LOD0_vs_LOD1.png', target_h=850)
    C.stitch_side_by_side([shots[0], shots[2]], PREV / f'{ASSET}_LOD0_vs_LOD2.png', target_h=850)

    co = np.array([v.co for v in main.data.vertices])
    size = (co.max(0) - co.min(0)).round(3).tolist()
    info = C.export_asset_bundle(
        asset_id=ASSET, name_zh='木板頂柴棚', root_obj=root, lod0_objs=[main], lod1_objs=[l1], lod2_objs=[l2], detail_objs=[det] + dl, col_obj=col,
        tex_paths=tex, tex_size=SIZE, min_tier='standard', origin_desc='bottom-center at z=0 (ground), front facing -Y',
        note=f'棚體 {size[0]} × {size[1]} × {size[2]} m（寬×深×高，含屋頂）；門前掉落的三根柴和碎屑另成 Detail_Fallen，往前多佔一段，可在低畫質隱藏。屋頂上下兩層舊木板搭接，前後各一根壓木壓住，端頭用麻繩束到長樑。棚內 {facts["logs"]} 根劈柴，十二種劈法，柴縫後半段另塞 {facts["sticks"]} 根細木條。背面靠牆放，屋頂由背面往正面降。',
        reference='art/references/QP05/prompt.txt (woodshed-three-view-cand-7.png); docs/execution/2026-12-04/refs/QP05 (H1-H3, N1)', export_dir=OUT)
    p = OUT / 'model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    mi['body_dimensions_m'] = size
    mi['logs_in_stack'] = facts['logs']
    mi['kindling_in_gaps'] = facts['sticks']
    mi['roof'] = {'boards_lower': 7, 'boards_upper': 6, 'press_poles': 2, 'gap_pole_to_upper_boards_mm': {'front': facts['press_gap_mm'][-1], 'back': facts['press_gap_mm'][1]}}
    mi['buried_faces_removed'] = {'lod0_tris_before': full_tris + C.tri_count(det), 'tris_removed': cut['tris_removed'], 'view_check': views}
    mi['texel_density_px_per_m'] = dens
    mi['atlas_use'] = rep
    mi['scans'] = 'ambientCG CC0: TreeEnd002, Wood059, Wood062, Bark012, Rope001 (read only while baking, not in the repo)'
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('QP05_EXPORT', json.dumps({'lods': info['lod_totals'], 'dims': info['dimensions_m'], 'body': size}))
