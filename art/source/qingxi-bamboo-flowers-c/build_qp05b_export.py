"""Export of the three woodsheds of build_qp05b.py (tile roof, lean-to, half empty). The way of build_qp05_export.py: three
2048 atlases, faces of the pile nobody can see taken out, every island as large as it is well seen, LODs, collision, files.
Here only what those three have and the board shed has not: tiles, clay bedding, field stones, bark sheets and split bamboo
get a flat layout of their own; long strips are cut in two so that they do not limit the scale of a whole sheet.

  blender -b -P build_qp05b.py -- export <tile|lean|half>
"""
import json
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import build_qp05_export as E
import qp_common as C
from build_qp_export import drop_uv_except

SIZE = E.SIZE
CRISP = {'Stack': 0.75, 'Frame': 0.35, 'Roof': 0.55}   # unsharp mask on the baked colour, against the softness of the bake
TAN = {'tile': math.tan(math.radians(21.5)), 'lean': math.tan(math.radians(25.0)), 'half': math.tan(math.radians(20.0))}
KIND = {
    'tile': dict(asset='QP05_Tile_A', zh='瓦頂柴棚', views='tile-three-view-cand-2.png',
                 roof=('Tiles', 'Ridge', 'Bedding', 'Batten'), aim=(1.20, 0.38, 1.60), clear=(1.56, 0.76, 2.00), sawn=True,
                 body=(-1.12, 1.12, -0.31, 0.31), slab=(-1.19, 1.19, -0.36, 0.35), z0=1.466 - 0.345 * TAN['tile'] - 0.030, thick=0.090),
    'lean': dict(asset='QP05_Lean_A', zh='靠牆斜頂柴棚', views='lean-three-view-cand-4.png',
                 roof=('Sheet', 'RoofPole', 'Press'), aim=(0.82, 0.42, 1.48), clear=(1.20, 0.80, 1.88), sawn=False,
                 body=(-0.71, 0.71, -0.32, 0.31), slab=(-0.80, 0.80, -0.36, 0.365), z0=1.452 - 0.375 * TAN['lean'] - 0.055, thick=0.070),
    'half': dict(asset='QP05_Half_A', zh='柴用掉一半的柴棚', views='half-three-view-cand-2.png',
                 roof=('Sheet', 'Strip', 'Batten'), aim=(1.00, 0.40, 1.39), clear=(1.38, 0.78, 1.80), sawn=True,
                 body=(-0.84, 0.84, -0.30, 0.30), slab=(-0.93, 0.93, -0.355, 0.365), z0=1.372 - 0.345 * TAN['half'] - 0.030, thick=0.065),
}
DROP = ('tone', 'age', 'crk', 'lift', 'pw', 'cut', 'gz', 'wind', 'phase', 'shade', 'yel', 'nr', 'part', 'grp', 'flatgrp')


def loops(me, name):
    a = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[name].data.foreach_get('uv', a)
    return a.reshape(-1, 2).astype(np.float64)


def store(o, uv, grp):
    """BakeUV in metres, each group of faces apart from the others."""
    me = o.data
    lg = np.repeat(grp, [p.loop_total for p in me.polygons])
    uv = uv.copy()
    for j in np.unique(grp):
        m = lg == j
        uv[m] -= uv[m].min(0)
        uv[m, 1] += 4.0 * j
    if 'BakeUV' not in me.uv_layers:
        me.uv_layers.new(name='BakeUV')
    me.uv_layers['BakeUV'].data.foreach_set('uv', uv.astype(np.float32).ravel())
    a = me.attributes.get('grp') or me.attributes.new('grp', 'INT', 'FACE')
    a.data.foreach_set('value', grp.astype(np.int32))


def flat_strip(o):
    """A split bamboo strip, bent or not: outer skin, inner side, the two split edges, the two ends."""
    me = o.data
    co = np.array([v.co for v in me.vertices])
    d = np.linalg.svd(co - co.mean(0), full_matrices=False)[2][0]
    n = np.sum([np.array(p.normal) * p.area for p in me.polygons if p.normal.z > 0.5], 0)
    n -= d * n.dot(d); n /= np.linalg.norm(n)
    w = np.cross(d, n)
    uv, grp = np.zeros((len(me.loops), 2)), np.zeros(len(me.polygons), np.int64)
    for p in me.polygons:
        q = np.array(p.normal)
        a = [q.dot(n), -q.dot(n), q.dot(w), -q.dot(w), q.dot(d), -q.dot(d)]
        g = int(np.argmax(a)); grp[p.index] = g
        u, v = ((d, w), (d, w), (d, n), (d, n), (w, n), (w, n))[g]
        for l in p.loop_indices:
            c = co[me.loops[l].vertex_index]
            uv[l] = c.dot(u), c.dot(v)
    store(o, uv, grp)


def flat_stone(o):
    """A field stone: opened by angle, a few pieces per stone."""
    me = o.data
    me.uv_layers.new(name='BakeUV')
    me.uv_layers.active = me.uv_layers['BakeUV']
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    me.polygons.foreach_set('select', np.ones(len(me.polygons), bool))
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    store(o, loops(me, 'BakeUV'), np.zeros(len(me.polygons), np.int64))


def halves(o, most=1.25):
    """Cut strips longer than `most` metres across the middle."""
    me = o.data
    uv, ct = loops(me, 'BakeUV'), np.array([p.loop_total for p in me.polygons])
    st = np.array([p.loop_start for p in me.polygons])
    grp = np.empty(len(ct), np.int32); me.attributes['grp'].data.foreach_get('value', grp)
    new, top = grp.astype(np.int64).copy(), int(grp.max())
    for g in np.unique(grp):
        m = np.repeat(grp == g, ct)
        lo, hi = uv[m, 0].min(), uv[m, 0].max()
        if hi - lo > most:
            top += 1
            new[(grp == g) & (np.add.reduceat(uv[:, 0], st) / ct > (lo + hi) / 2)] = top
    if top > grp.max():
        store(o, uv, new)


def lay_flat(o):
    kind = o.name.split('_')[0]
    if 'FlatUV' in o.data.uv_layers:
        g = np.empty(len(o.data.polygons), np.int32); o.data.attributes['flatgrp'].data.foreach_get('value', g)
        store(o, loops(o.data, 'FlatUV'), g.astype(np.int64))
    elif kind == 'Strip':
        flat_strip(o)
    elif kind == 'Stone':
        flat_stone(o)
    elif kind in ('Sheet', 'Batten'):          # built like a board
        name = o.name
        o.name = 'Board_tmp'
        E.lay_flat(o)
        o.name = name
    else:
        E.lay_flat(o)
    if kind not in ('Log', 'Fallen', 'Flake', 'Tiles', 'Ridge', 'Stone'):
        halves(o)


def is_rope(o):
    return o.data.materials[0].name.split('.')[0] == 'M_QP_Rope'


def kind_of(o):
    n = o.name.split('_')[0]
    if is_rope(o):
        return 'rope'
    if n == 'Log':
        return 'kindling' if '_K' in o.name else 'log'
    return {'Flake': 'fallen', 'Fallen': 'fallen', 'Twigs': 'twig'}.get(n, n.lower())


def islands(bm):
    bm.faces.ensure_lookup_table()
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        seen.add(f.index)
        part = [f]
        for g in part:                                             # grows while it is walked
            for v in g.verts:
                for h in v.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); part.append(h)
        out.append(part)
    return out


def lean_on(o, most=12, tol=0.002):
    """A small stick that lay against faces nobody sees hangs in the air once those are gone: press it on to the nearest log
    that is left. Returns how many were moved."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    parts, n = islands(bm), 0
    of = {f.index: i for i, part in enumerate(parts) for f in part}
    faces = [(f.index, [v.co.copy() for v in f.verts]) for f in bm.faces]
    P, T, own = [], [], []
    for i, co in faces:
        for k in range(1, len(co) - 1):
            T.append((len(P), len(P) + k, len(P) + k + 1)); own.append(of[i])
        P += co
    tree = BVHTree.FromPolygons(P, T, epsilon=0.0)
    for i, part in enumerate(parts):
        if len(part) > most:
            continue
        mine = [j for j, w in enumerate(own) if w == i]
        if any(own[b] != i for _, b in BVHTree.FromPolygons(P, [T[j] for j in mine], epsilon=0.0).overlap(tree)):
            continue
        if any(own[j] != i for v in {v for f in part for v in f.verts} for _, _, j, _ in tree.find_nearest_range(v.co, tol)):
            continue
        best = None
        for e in {e for f in part for e in f.edges}:
            a, b = (v.co for v in e.verts)
            for q in np.linspace(0, 1, 2 + int((b - a).length / 0.01)):
                p = a.lerp(b, float(q))
                for hit, _, j, d in tree.find_nearest_range(p, 0.03):
                    if own[j] != i and (best is None or d < best[0]):
                        best = (d, hit - p)
        if best and best[0] > 1e-6:
            m = best[1] + best[1].normalized() * 0.0004
            for v in {v for f in part for v in f.verts}:
                v.co += m
            n += 1
            print('QP05B_LEAN_ON', round(best[0] * 1000, 1), 'mm', [round(c, 3) for c in part[0].verts[0].co])
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return n


def drop_specks(o, most=10, area=0.0010):
    """What split_buried leaves deep in a crack: a few small faces with nothing around them. Take them out."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    gone = [f for part in islands(bm) if len(part) <= most and sum(g.calc_area() for g in part) < area for f in part]
    n = sum(len(f.verts) - 2 for f in gone)
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    print('QP05B_SPECKS', n)
    return n


def edges_again(o, degrees=38.0):
    """The collapse loses some of the sharp edges, and then a log's flat end is shaded like a pillow: mark them again by angle."""
    me = o.data
    was = me.attributes.get('sharp_edge')
    old = np.zeros(len(me.edges), bool)
    if was:
        was.data.foreach_get('value', old)
    bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
    new = np.array([len(e.link_faces) != 2 or e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > math.radians(degrees) for e in bm.edges])
    bm.free()
    if me.has_custom_normals:
        me.free_normals_split() if hasattr(me, 'free_normals_split') else me.attributes.remove(me.attributes['custom_normal'])
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    a = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
    a.data.foreach_set('value', old | new)
    me.update()


def collision(k, parent):
    """One mesh of two closed blocks: what stands between the posts, and the sloping roof with its overhang."""
    K = KIND[k]
    bm = bmesh.new()

    def block(x0, x1, y0, y1, bottom, top):
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        a = [bm.verts.new((x, y, bottom(y))) for x, y in pts]
        b = [bm.verts.new((x, y, top(y))) for x, y in pts]
        bm.faces.new(a[::-1]); bm.faces.new(b)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    roof = lambda y: K['z0'] + y * TAN[k]   # noqa: E731
    block(*K['body'], lambda y: 0.0, lambda y: roof(y) - 0.001)
    block(*K['slab'], roof, lambda y: roof(y) + K['thick'])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f'{K["asset"]}_Collision')
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.display_type, o.parent = 'WIRE', parent
    return o


def note(k, size, f):
    s = f'棚體 {size[0]} × {size[1]} × {size[2]} m（寬×深×高，含屋頂）；'
    if k == 'tile':
        t = f['tiles']
        return s + (f'小青瓦 {t["troughs"] + t["covers"]} 片（仰瓦 {t["troughs"]}、蓋瓦 {t["covers"]}，同一個尺寸，{t["rows"]} 排），上緣一排壓頂瓦 {t["ridge"]} 片坐在草泥上；有幾片滑開，簷口缺三個角。'
                    f'四根去皮木柱立在一圈毛石上。棚內 {f["logs"]} 根柴（整根圓木和劈柴混放），柴縫另塞 {f["sticks"]} 根細木條。三根柴和碎屑掉在前面，另成 Detail_Fallen，可在低畫質隱藏。')
    if k == 'lean':
        return s + (f'背面靠牆放。前面兩根帶杈的樹幹托住前樑，後面兩根帶皮木柱；屋面是 {f["roof_poles"]} 根並排的帶皮圓木，上面蓋整張樹皮，用兩根彎木壓住，麻繩縫牢。'
                    f'柴順著牆放，分左右兩排，共 {f["logs"]} 根。兩根柴和碎屑掉在前面，另成 Detail_Fallen，可在低畫質隱藏。')
    return s + (f'帶皮木柱，三層樹皮瓦用竹片壓住、麻繩縫牢。柴靠左邊堆，往右一階一階降下去，右邊三分之一用空了，露出底下兩根墊木；棚內 {f["logs"]} 根柴，柴縫另塞 {f["sticks"]} 根細木條。'
                '左邊靠著一捆乾樹枝，所以左邊比右邊多凸出一點，原點仍在四根柱子的正中間。地上的柴和碎屑另成 Detail_Fallen，可在低畫質隱藏。')


def run(k, body, detail, facts):
    K = KIND[k]
    asset = K['asset']
    E.AIM, E.CLEAR, E.SAWN_FRONT = K['aim'], K['clear'], K['sawn']
    E.CACHE = cache = C.TOOLING_ROOT / f'bake-cache/qingxi-bamboo-flowers-c/QP05/{asset}'
    out, prev = E.OUT.parent / asset, E.PREV
    cache.mkdir(parents=True, exist_ok=True)
    for o in body + detail:
        assert not o.modifiers and o.matrix_world.is_identity, o.name
        lay_flat(o)
    used = sorted({n.image.name.split('_')[0] for o in body + detail for m in o.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image})
    print('QP05B_SCANS', used)
    E.number(body + detail)
    kinds = [kind_of(o) for o in body + detail]
    groups = {}
    for o in body:
        n = o.name.split('_')[0]
        g = 'Stack' if n == 'Log' else 'Roof' if n in K['roof'] or (is_rope(o) and k != 'tile') else 'Frame'
        groups.setdefault(g, []).append(o)
    stack = E.join(groups.pop('Stack'), 'Stack')
    frames = {g: E.join(l, g) for g, l in sorted(groups.items())}   # Frame, Roof
    det = E.join(detail, f'{asset}_Detail_Fallen_LOD0')
    fr = list(frames.values())
    full = C.tri_count(stack) + sum(C.tri_count(o) for o in fr) + C.tri_count(det)
    buried, cut = E.split_buried(stack, fr)
    cut['tris_removed'] += drop_specks(stack)
    lean_on(stack)
    views = E.check_views([stack, buried] + fr, [stack] + fr)
    vis = E.seen([stack, det, buried] + fr)
    atlases = [('Stack', [stack], [vis[0]])] + [(g, [o], [v]) for (g, o), v in zip(frames.items(), vis[3:])]
    home = next(t for t in atlases if t[0] == 'Frame')
    home[1].append(det); home[2].append(vis[1])
    rep = {tag: E.unwrap(objs, v) for tag, objs, v in atlases}
    dens = E.density([(o, v) for _, objs, vs in atlases for o, v in zip(objs, vs)], kinds)
    view = dict(az_deg=-20, el_deg=12, dist_mult=0.42, lens=50, res=(1100, 900))
    a, b = cache / 'pre.png', cache / 'post.png'
    C.render_quick_view([stack, det, buried] + fr, a, **view)
    tex, mats = {}, {}
    for tag, objs, _ in atlases:
        t = C.bake_pbr_atlas(objs, cache, prefix=f'{asset}_{tag}', size=SIZE, samples=24, ao_samples=64, margin=6)
        E.crisp(t['Albedo'], CRISP[tag])
        tex.update({f'{tag}_{n}': v for n, v in t.items()})
        mats[tag] = C.make_baked_pbr_material(f'M_{asset}_{tag}', t)
    for tag, objs, _ in atlases:
        for o in objs:
            drop_uv_except(o, 'BakeUV')
            o.data.materials.clear()
            o.data.materials.append(mats[tag])
            o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), np.int32))
            for n in DROP:
                if n in o.data.attributes:
                    o.data.attributes.remove(o.data.attributes[n])
    bpy.data.objects.remove(buried, do_unlink=True)
    main = E.join([stack] + fr, f'{asset}_LOD0')
    C.render_quick_view([main, det], b, **view)
    C.stitch_side_by_side([a, b], prev / f'{asset}_pre_vs_post_bake.png', target_h=900)

    root = bpy.data.objects.new(asset, None)
    bpy.context.scene.collection.objects.link(root)
    main.parent = det.parent = root
    l1, l2 = (C.make_decimated_lod(main, f'{asset}_LOD{i}', r, parent=root) for i, r in ((1, 0.50), (2, 0.15)))
    dl = [C.make_decimated_lod(det, f'{asset}_Detail_Fallen_LOD{i}', r, parent=root) for i, r in ((1, 0.50), (2, 0.15))]
    for o in [l1, l2] + dl:
        edges_again(o)
    col = collision(k, root)
    shots = []
    for i, (m, d) in enumerate(((main, det), (l1, dl[0]), (l2, dl[1]))):
        shots.append(cache / f'lod{i}.png')
        C.render_quick_view([m, d], shots[-1], az_deg=-30, el_deg=18, dist_mult=1.25, lens=50, res=(1100, 850))
    C.stitch_side_by_side(shots[:2], prev / f'{asset}_LOD0_vs_LOD1.png', target_h=850)
    C.stitch_side_by_side([shots[0], shots[2]], prev / f'{asset}_LOD0_vs_LOD2.png', target_h=850)

    co = np.array([v.co for o in (main, det) for v in o.data.vertices])
    bc = np.array([v.co for v in main.data.vertices])
    size = (bc.max(0) - bc.min(0)).round(3).tolist()
    info = C.export_asset_bundle(
        asset_id=asset, name_zh=K['zh'], root_obj=root, lod0_objs=[main], lod1_objs=[l1], lod2_objs=[l2], detail_objs=[det] + dl, col_obj=col,
        tex_paths=tex, tex_size=SIZE, min_tier='standard', origin_desc='middle of the four posts at z=0 (ground), front facing -Y',
        note=note(k, size, facts), reference=f'art/references/QP05/prompt-tile-lean-half.txt ({K["views"]}); docs/execution/2026-12-04/refs/QP05 (H1-H3, N1)', export_dir=out)
    p = out / 'model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    xc = float(co[:, 0].min() + co[:, 0].max()) / 2
    if abs(xc) > 0.015:
        mi['origin_x_centre_m'] = round(xc, 4)
    mi['body_dimensions_m'] = size
    mi['logs_in_stack'], mi['kindling_in_gaps'] = facts['logs'], facts['sticks']
    for n in ('tiles', 'roof_poles'):
        if n in facts:
            mi[n] = facts[n]
    mi['buried_faces_removed'] = {'lod0_tris_before': full, 'tris_removed': cut['tris_removed'], 'view_check': views}
    mi['texel_density_px_per_m'] = dens
    mi['atlas_use'] = rep
    haven = {'ClayPlaster': 'clay_plaster', 'PineBark': 'pine_bark', 'CedarBark': 'chinese_cedar_bark', 'WornRock': 'worn_rock_natural_01'}
    mi['scans'] = 'CC0, read only while baking, not in the repo: ambientCG ' + ', '.join(n for n in used if n not in haven) + '; Poly Haven ' + ', '.join(haven[n] for n in used if n in haven)
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('QP05B_EXPORT', k, json.dumps({'lods': info['lod_totals'], 'dims': info['dimensions_m'], 'body': size, 'x_centre': round(xc, 4)}))
