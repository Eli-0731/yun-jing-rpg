"""Export one QP06b training post: build, bake one 2048 atlas, LOD1/LOD2, collision, files.

  blender -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/qp06b_export.py -- <A|B|C|D|E>

Log, torn fibres, ropes, stones and earth become <asset>_LOD0..2, the grass <asset>_Detail_Grass_LOD0..2 (may be hidden); one material.
The lower levels are not collapsed blindly: every log, rope and sliver is a grid that knows its rows and columns (qp_post.Buf), so a level keeps whole
rows and columns with the atlas corners they had; the big cracks stay open and the ropes stay round. Only stones and earth go to the decimator.
Bake intermediates: workspaces/tooling/bake-cache (outside the repo). Afterwards run strip_local_paths.py and validate_qp.py.
"""
from pathlib import Path
import json
import math
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, HERE.parent / 'qingxi-interiors-c'):
    sys.path.insert(0, str(p))
import build_qn02d_common as C   # noqa: E402   bake passes, baked material, decimated LODs, file export
import qn_gpu                    # noqa: E402
import qp06b                     # noqa: E402

SET = 'qingxi-bamboo-flowers-c/QP06b'
PX = 2048
DENSITY = {'Stones': 0.80, 'Earth': 0.62, 'Clods': 0.62, 'Blades': 0.50, 'Fray': 0.9}      # share of the log's texel density


def sel(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def join(objs, name):
    if len(objs) > 1:
        sel(objs)
        bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name
    return objs[0]


def triangulate(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
    bm.to_mesh(o.data); bm.free()


def get_uv(o):
    a = np.empty(len(o.data.loops) * 2, np.float32)
    o.data.uv_layers['BakeUV'].data.foreach_get('uv', a)
    return a.reshape(-1, 2)


def set_uv(o, a):
    o.data.uv_layers['BakeUV'].data.foreach_set('uv', a.astype(np.float32).ravel())


def uv_area(o, uv):
    return sum(abs(sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))) / 2 for q in (uv[list(p.loop_indices)] for p in o.data.polygons))


def unwrap(objs):
    """Everything is laid out in metres already (stones: smart project, scaled to metres); pack it into one square."""
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers['BakeUV']
        if o.get('unwrap'):
            sel([o])
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.002, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode='OBJECT')
            uv = get_uv(o)
            set_uv(o, uv * math.sqrt(sum(p.area for p in o.data.polygons) / uv_area(o, uv)))
        k = DENSITY.get(o.name.split('.')[0], 1.0)
        if k != 1:
            set_uv(o, get_uv(o) * k)
    a0 = uv_area(objs[0], get_uv(objs[0]))
    sel(objs)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=3.0 / PX, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    tot = sum(uv_area(o, get_uv(o)) for o in objs)
    px = math.sqrt(uv_area(objs[0], get_uv(objs[0])) / a0) * PX
    print(f'UV: {tot:.0%} of the atlas used, {px:.0f} px/m on the log')
    return round(px)


def image(path):
    im = bpy.data.images.load(str(path), check_existing=False)
    im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    return im, a.reshape(h, w, 4)


def store(im, a, path):
    im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel()); im.filepath_raw = str(path); im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)


def fill_unbaked(tex):
    """Texels no island covers stay black after the bake; a face smaller than a texel then shows black. Fill them from round about."""
    ims = {k: image(tex[k]) for k in ('Albedo', 'Normal', 'ORM', 'MaskURP')}
    ok = ims['ORM'][1][:, :, 1] > 0.004
    for k, (im, a) in ims.items():
        lv = [(a * ok[..., None], ok.astype(np.float32))]
        while lv[-1][1].shape[0] > 1:
            c, w = lv[-1]
            n = c.shape[0] // 2
            c, w = c.reshape(n, 2, n, 2, 4).sum((1, 3)), w.reshape(n, 2, n, 2).sum((1, 3))
            lv.append((c / np.maximum(w, 1e-9)[..., None] * (w > 0)[..., None], (w > 0).astype(np.float32)))
        out = lv[-1][0]
        for c, w in lv[-2::-1]:
            out = np.where(w[..., None] > 0, c, out.repeat(2, 0).repeat(2, 1))
        store(im, out, tex[k])
    print(f'FILLED {100 * (1 - ok.mean()):.1f}%')


def blur(c, r=1):
    for ax in (0, 1):
        c = 0.25 * np.roll(c, r, ax) + 0.5 * c + 0.25 * np.roll(c, -r, ax)
    return c


def crisp(tex, k_col, k_nrm):
    """Averaging into texels takes the finest grain away: a light unsharp mask on the colours, and the same on the slopes of the normals."""
    im, a = image(tex['Albedo'])
    c = a[..., :3].copy()
    a[..., :3] = np.clip(c + k_col * (c - blur(c)), 0, 1)
    store(im, a, tex['Albedo'])
    im, a = image(tex['Normal'])
    c = a[..., :2] * 2 - 1
    c = c + k_nrm * (c - blur(blur(c), 2))
    c *= np.minimum(1.0, 0.92 / np.maximum(np.linalg.norm(c, axis=2), 1e-6))[..., None]
    a[..., :2] = c * 0.5 + 0.5
    a[..., 2] = np.sqrt(1 - (c * c).sum(2)) * 0.5 + 0.5
    store(im, a, tex['Normal'])


def halve(tex):
    """Baked at twice the size: the finest fibres are averaged into the texels instead of flickering from one to the next."""
    for k in ('Albedo', 'Normal', 'ORM', 'MaskURP'):
        im, a = image(tex[k])
        n = a.shape[0] // 2
        lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        if k == 'Albedo':
            a[..., :3] = lin(a[..., :3])
        bpy.data.images.remove(im)
        a = a.reshape(n, 2, n, 2, 4).mean((1, 3))
        if k == 'Albedo':
            c = a[..., :3]
            a[..., :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
        if k == 'Normal':
            q = a[..., :3] * 2 - 1
            a[..., :3] = q / np.maximum(np.linalg.norm(q, axis=2), 1e-6)[..., None] * 0.5 + 0.5
        store(bpy.data.images.new(k, n, n, alpha=True, is_data=True), a, tex[k])


def open_ao(tex, objs, least):
    """Thin loose things (blades, slivers) shade themselves too much: their AO is not let below `least`."""
    box = []
    for o in objs:
        uv = get_uv(o)
        for p in o.data.polygons:
            q = uv[list(p.loop_indices)]
            box.append((*q.min(0), *q.max(0)))
    for k, ch in (('ORM', 0), ('MaskURP', 1)):
        im, a = image(tex[k])
        for u0, v0, u1, v1 in box:
            q = a[max(0, int(v0 * PX) - 1):int(v1 * PX) + 2, max(0, int(u0 * PX) - 1):int(u1 * PX) + 2, ch]
            np.maximum(q, least, out=q)
        store(im, a, tex[k])


# ------------------------------------------------------------------ levels of detail
def point_data(me, name):
    a = np.empty(len(me.vertices), np.float32)
    me.attributes[name].data.foreach_get('value', a)
    return np.rint(a).astype(int)


def grid_levels(m, grids, share):
    me = m.data
    tri = lambda ps: sum(len(p.vertices) - 2 for p in ps)
    gid, row, col = (point_data(me, k) for k in ('gid', 'row', 'col'))
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    layer = me.uv_layers['BakeUV'].data
    faces, loose = {}, []
    for p in me.polygons:
        g = gid[p.vertices[0]]
        (faces.setdefault(g, []) if g else loose).append(p)
    keep, n_loose, n_all = {p.index for p in loose}, tri(loose), tri(me.polygons)
    ids = {}
    for i, g in enumerate(gid):
        if g:
            ids.setdefault(g, {})[row[i], col[i]] = i
    out = []
    for lv in (0, 1):
        VS, FS, TS, soft = [], [], [], []
        for g, ps in faces.items():
            s = grids[g]
            if s.get('drop', (False, False))[lv]:
                continue
            n, uv, sense, tot, at = s['cols'], {}, 0.0, s['total'], ids[g]
            for p in ps:
                q = [(row[v], col[v]) for v in p.vertices]
                if any(c < 0 for _, c in q):                                     # round the point in the middle of the top
                    K = {c for _, c in q if c >= 0}
                    k0 = n - 1 if K == {0, n - 1} else min(K)
                    for (r, c), li in zip(q, p.loop_indices):
                        uv[tot - 1, k0, 2 if c < 0 else (c - k0) % n] = tuple(layer[li].uv)
                    continue
                K = {c for _, c in q}
                r0, k0 = min(r for r, _ in q), (n - 1 if K == {0, n - 1} and n > 2 else min(K))
                cc = [(r - r0, (c - k0) % n) for r, c in q]
                assert max(x for t in cc for x in t) == 1, ('not a grid', s, q)
                for t, li in zip(cc, p.loop_indices):
                    uv[r0, k0, t] = tuple(layer[li].uv)
                sense += sum(a[1] * b[0] - b[1] * a[0] for a, b in zip(cc, cc[1:] + cc[:1]))
            new = {}

            def pt(r, k):
                if (r, k) not in new:
                    q = co[at[r, k]]
                    if s.get('round_') and 0 < r < tot - 1:                        # a rope's strands are drawn, not modelled, from here on
                        mid = np.mean([co[at[r, j]] for j in range(n)], 0)
                        d = q - mid
                        q = mid + d / np.linalg.norm(d) * s['round_']
                    new[r, k] = len(VS); VS.append(tuple(q))
                return new[r, k]
            rows, ks = s['rows'][lv], s['keep'][lv]
            pairs = list(zip(ks, (*ks[1:], ks[0])))
            for a, b in zip(rows, rows[1:]):
                for k, k2 in pairs:
                    kb = (k2 - 1) % n
                    cell = [((a, k), uv[a, k, (0, 0)]), ((a, k2), uv[a, kb, (0, 1)]), ((b, k2), uv[b - 1, kb, (1, 1)]), ((b, k), uv[b - 1, k, (1, 0)])]
                    P = [V(VS[pt(*x)]) for x, _ in cell]
                    cell = cell if sense > 0 else cell[::-1]
                    if (P[0] - P[2]).length > (P[1] - P[3]).length:
                        cell = cell[1:] + cell[:1] if sense > 0 else cell[1:] + cell[:1]
                    for w in ((0, 1, 2), (0, 2, 3)):
                        q = [V(VS[pt(*cell[i][0])]) for i in w]
                        if (q[1] - q[0]).cross(q[2] - q[0]).length < 2e-9:
                            continue
                        FS.append(tuple(pt(*cell[i][0]) for i in w)); TS += [cell[i][1] for i in w]
            soft += [s['kind'] == 'cord'] * (len(VS) - len(soft))
            if s.get('apex'):
                r, top = rows[-1], len(VS)
                VS.append(tuple(co[at[tot, -1]]))
                for k, k2 in pairs:
                    kb = (k2 - 1) % n
                    c = [(pt(r, k), uv[r, k, (0, 0)] if (r, k, (0, 0)) in uv else uv[r, k, 0]), (pt(r, k2), uv[r, kb, (0, 1)] if (r, kb, (0, 1)) in uv else uv[r, kb, 1]), (top, uv[tot - 1, k, 2])]
                    c = c if sense > 0 else c[::-1]
                    FS.append(tuple(i for i, _ in c)); TS += [t for _, t in c]
                soft.append(False)
        x = bpy.data.meshes.new(f'G{lv}')
        x.from_pydata(VS, [], FS)
        x.uv_layers.new(name='BakeUV').data.foreach_set('uv', np.array(TS, np.float32).ravel())
        x.polygons.foreach_set('use_smooth', [True] * len(FS))
        x.materials.append(me.materials[0]); x.update()
        x.set_sharp_from_angle(angle=math.radians(52))
        for e in x.edges:                                                          # a rope stays round however few sides it has
            if e.use_edge_sharp and soft[e.vertices[0]] and soft[e.vertices[1]]:
                e.use_edge_sharp = False
        go = bpy.data.objects.new(x.name, x); bpy.context.scene.collection.objects.link(go)
        if not n_loose:                                                            # a rail has no stones or earth
            drop(go); go.name = f'L{lv}'
            print(f'LOD{lv + 1}: grids {len(FS)}, {len(FS) / n_all:.0%}')
            out.append(go)
            continue
        rest = m.copy(); rest.data = me.copy(); bpy.context.scene.collection.objects.link(rest)
        bm = bmesh.new(); bm.from_mesh(rest.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES')
        bm.to_mesh(rest.data); bm.free()
        k = (share[lv] * n_all - len(FS)) / n_loose
        k = min((0.75, 0.40)[lv], max((0.45, 0.20)[lv], k))
        l = C.make_decimated_lod(rest, f'R{lv}', k)
        bpy.data.objects.remove(rest, do_unlink=True)
        l.data.set_sharp_from_angle(angle=math.radians(52))
        drop(l); drop(go)
        x = join([go, l], f'L{lv}')
        print(f'LOD{lv + 1}: grids {len(FS)}, stones and earth at {k:.2f}, together {tri(x.data.polygons) / n_all:.0%}')
        out.append(x)
    return out


def blade_levels(o, grids):
    """Fewer blades, wider ones: 22 points and 18 triangles each (two sides)."""
    me = o.data
    n = len(me.vertices) // 22
    rank = np.array([grids[g]['rank'] for g in point_data(me, 'gid')[::22]])
    order = np.argsort(np.argsort(rank))
    out = []
    for share, wide in ((0.50, 1.45), (0.17, 2.3)):
        on = order < max(4, round(n * share))
        x = o.copy(); x.data = me.copy(); bpy.context.scene.collection.objects.link(x)
        co = np.empty(n * 66, np.float32); x.data.vertices.foreach_get('co', co); co = co.reshape(n, 22, 3)
        for s in (0, 11):
            for j in range(5):
                a, b = s + 2 * j, s + 2 * j + 1
                mid = (co[:, a] + co[:, b]) / 2
                co[:, a], co[:, b] = mid + (co[:, a] - mid) * wide, mid + (co[:, b] - mid) * wide
        x.data.vertices.foreach_set('co', co.ravel())
        bm = bmesh.new(); bm.from_mesh(x.data); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not on[v.index // 22]], context='VERTS')
        bm.to_mesh(x.data); bm.free()
        x.data.update()
        out.append(x)
    return out


def ground_normals(o, up=0.72):
    me = o.data
    me.normals_split_custom_set([tuple((p.normal * (1 - up) + V((0, 0, up))).normalized()) for p in me.polygons for _ in p.loop_indices])


def drop(o):
    for l in [l.name for l in o.data.uv_layers if l.name != 'BakeUV']:
        o.data.uv_layers.remove(o.data.uv_layers[l])
    uv = {l.name for l in o.data.uv_layers}
    for a in [a.name for a in o.data.attributes if not a.is_internal and not a.is_required and a.name not in uv | {'sharp_face', 'sharp_edge', 'material_index', 'custom_normal'}]:
        o.data.attributes.remove(o.data.attributes[a])


def collision(name, L, sides=10):
    bm = bmesh.new()
    rings = []
    for z in (0.0, L.H * 0.5, L.H):
        x, y = L.axis(z)
        rings.append([bm.verts.new((x + (L.R * 1.04) * math.cos(2 * math.pi * k / sides), y + (L.R * 1.04) * math.sin(2 * math.pi * k / sides), z)) for k in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.display_type = 'WIRE'
    return o


def run(which):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    qn_gpu.use_gpu(sc)
    d = qp06b.build(which)
    asset, main, grass, grids = d['asset'], d['main'], d['grass'], d['grids']
    for o in main + grass:
        triangulate(o)
    px = unwrap(main + grass)
    me = bpy.data.meshes.new('AOGround'); me.from_pydata([(-20, -20, -.002), (20, -20, -.002), (20, 20, -.002), (-20, 20, -.002)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new('AOGround', me); sc.collection.objects.link(ground)
    sc.world = bpy.data.worlds.new('W'); sc.world.light_settings.distance = 0.5
    parts = main + grass                                                         # baked as one mesh: five passes instead of five for every part
    twin = []
    for o in parts:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); twin.append(q); o.hide_render = True
    twin = join(twin, 'BakeTwin')
    tex = C.bake_pbr_atlas([twin], ROOT.parent / 'tooling/bake-cache' / SET / asset, prefix=f'{asset}_Post', size=2 * PX, samples=4, ao_samples=16, margin=12)
    bpy.data.objects.remove(ground, do_unlink=True); bpy.data.objects.remove(twin, do_unlink=True)
    for o in parts:
        o.hide_render = False
    fill_unbaked(tex)
    halve(tex)
    crisp(tex, 0.40, 0.25)
    open_ao(tex, grass, 0.80)
    open_ao(tex, [o for o in main if o.name == 'Fray'], 0.62)
    mat = C.make_baked_pbr_material(f'M_{asset}_Post', tex)
    root = bpy.data.objects.new(asset, None); sc.collection.objects.link(root)
    for o in main + grass:
        o.data.materials.clear(); o.data.materials.append(mat)
    m = join(main, f'{asset}_LOD0')
    lods = [m] + grid_levels(m, grids, (0.50, 0.148))                            # a little room: the grass, thinned apart, keeps more than 15 %
    g0 = join(grass, f'{asset}_Detail_Grass_LOD0')
    det = [g0] + blade_levels(g0, grids)
    for i, (o, g) in enumerate(zip(lods, det)):
        o.name = o.data.name = f'{asset}_LOD{i}'
        g.name = g.data.name = f'{asset}_Detail_Grass_LOD{i}'
        drop(o); drop(g); ground_normals(g)
    col = collision(f'{asset}_Collision', d['log'])
    for o in lods + det + [col]:
        o.parent = root
    for coll in (bpy.data.materials, bpy.data.images, bpy.data.meshes, bpy.data.worlds):
        for x in list(coll):
            if x.users == 0 or (coll is bpy.data.materials and x != mat):
                coll.remove(x)
    out = ROOT / 'art/exports' / SET / asset
    out.mkdir(parents=True, exist_ok=True)
    s = d['spec']
    C.export_asset_bundle(
        asset_id=asset, name_zh=d['zh'], root_obj=root, lod0_objs=[lods[0]], lod1_objs=[lods[1]], lod2_objs=[lods[2]], detail_objs=det, col_obj=col,
        tex_paths=tex, tex_size=PX, min_tier='standard', origin_desc='foot of the post, middle of the log, z = 0 on the ground; the beaten side faces -Y',
        note='Training post for the middle of the training ground. Detail_Grass may be hidden on low settings; the stones have no collision.',
        reference='art/references/QP06b/trainingpost-three-view-cand-3.png', export_dir=out)
    p = out / 'model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    mi['post_height_m'], mi['post_diameter_m'], mi['texel_density_px_per_m'] = s['H'], round(2 * s['R'], 3), px
    mi['texture_size_px'] = {'Post': PX}
    xc = (mi['bounds_min_m'][0] + mi['bounds_max_m'][0]) / 2
    if abs(xc) > 0.015:
        mi['origin_x_centre_m'] = round(xc, 4)
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('QP06B_EXPORT', asset, json.dumps(mi['lod_totals']), mi['dimensions_m'])


if __name__ == '__main__':
    run(sys.argv[sys.argv.index('--') + 1])
