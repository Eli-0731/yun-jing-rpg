"""Export the QP06a training-ground fence, one group of pieces after the other: build, bake one 2048 atlas for the group, LOD1/LOD2, collision, files.

  blender -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/qp06a_export.py -- <PostsAB|PostsCD|RailsAB|RailCorner|Gate>

RailCorner: Rail_C and Corner_A. The pieces of a group share their maps (QP06a/Textures) and their material, so a whole fence needs five materials. Baked the same way as the training posts (qp06b_export): at twice the size and averaged down; the lower levels keep whole
rows and columns of every log and rope. Bake intermediates: workspaces/tooling/bake-cache (outside the repo). Afterwards run strip_local_paths.py and
validate_qp.py on every piece.
"""
from pathlib import Path
import json
import math
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector as V

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qp06b_export as E   # noqa: E402   bake helpers and levels of detail
import qp06a               # noqa: E402

C, ROOT = E.C, E.ROOT
C.MARGIN_TYPE = 'ADJACENT_FACES'
SET = 'qingxi-bamboo-flowers-c/QP06a'
PX = 2048
E.DENSITY.update({f'Rope{k}{i}': 0.76 for k in ('', 'L', 'R') for i in range(3)})      # half of a rope lies against the wood; its strands are modelled
PARTS = ('main', 'pole', 'grass', 'earth')


def collision(name, parts, sides=8):
    """parts: ('post', log, x) a prism along the log | ('box', low corner, high corner) | ('bar', end, end, radius) a pole lying askew"""
    bm = bmesh.new()

    def tube(rings):
        rs = [[bm.verts.new(p) for p in r] for r in rings]
        n = len(rs[0])
        for a, b in zip(rs, rs[1:]):
            for k in range(n):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        bm.faces.new(rs[0][::-1]); bm.faces.new(rs[-1])
    for kind, *w in parts:
        if kind == 'post':
            L, x0 = w[0], w[1] if len(w) > 1 else 0.0
            tube([[(x0 + L.axis(z)[0] + L.R * 1.04 * math.cos(2 * math.pi * k / sides), L.axis(z)[1] + L.R * 1.04 * math.sin(2 * math.pi * k / sides), z) for k in range(sides)] for z in (0.0, L.H * 0.5, L.H)])
        elif kind == 'box':
            a, b = w
            tube([[(a[0], a[1], z), (b[0], a[1], z), (b[0], b[1], z), (a[0], b[1], z)] for z in (a[2], b[2])])
        else:
            p, q, r = V(w[0]), V(w[1]), w[2]
            t = (q - p).normalized(); s = t.cross(V((0, 0, 1))).normalized(); u = s.cross(t)
            tube([[tuple(m + (s * math.cos(2 * math.pi * k / 6) + u * math.sin(2 * math.pi * k / 6)) * r) for k in range(6)] for m in (p, q)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.display_type = 'WIRE'
    return o


def fit(size, side, order):
    """Rectangles (n, 2) into a square, one after the other in that order, each into the corner where it leaves least over (maximal free rectangles), turned if that is
    better. -> (n, 3): x, y, turned; None if they do not fit."""
    free = np.array([[0.0, 0.0, side, side]])
    out = np.zeros((len(size), 3))
    for i in order:
        w, h = size[i]
        best = None
        for turned, (a, b) in enumerate(((w, h), (h, w))):
            dw, dh = free[:, 2] - free[:, 0] - a, free[:, 3] - free[:, 1] - b
            ok = (dw >= 0) & (dh >= 0)
            if ok.any():
                k = np.where(ok, np.minimum(dw, dh) + 1e-4 * np.maximum(dw, dh), 1e9)
                j = int(k.argmin())
                if best is None or k[j] < best[0]:
                    best = (k[j], j, turned, a, b)
        if best is None:
            return None
        _, j, turned, a, b = best
        x0, y0 = free[j, :2]
        x1, y1 = x0 + a, y0 + b
        out[i] = x0, y0, turned
        cut = (free[:, 0] < x1) & (free[:, 2] > x0) & (free[:, 1] < y1) & (free[:, 3] > y0)
        c = free[cut]
        new = []
        for col, v, side_ in ((2, x0, c[:, 0] < x0), (0, x1, c[:, 2] > x1), (3, y0, c[:, 1] < y0), (1, y1, c[:, 3] > y1)):
            q = c[side_].copy(); q[:, col] = v; new.append(q)
        new = np.unique(np.concatenate(new), axis=0)
        new = new[(new[:, 2] - new[:, 0] > 3) & (new[:, 3] - new[:, 1] > 3)]
        old = free[~cut]
        full = np.concatenate([old, new])
        inside = (full[None, :, 0] <= new[:, None, 0]) & (full[None, :, 1] <= new[:, None, 1]) & (full[None, :, 2] >= new[:, None, 2]) & (full[None, :, 3] >= new[:, None, 3])
        free = np.concatenate([old, new[inside.sum(1) == 1]])
    return out


def unwrap(objs, gap=4.0):
    """Everything is laid out in metres already, nearly all of it in strips: pack them as rectangles, closer than Blender's own packer does. -> px per metre"""
    isl = []                                                                     # (object, its loops)
    for o in objs:
        me = o.data
        me.uv_layers.active = me.uv_layers['BakeUV']
        uv = E.get_uv(o) * E.DENSITY.get(o.name.split('.')[0], 1.0)
        E.set_uv(o, uv)
        up = list(range(len(me.polygons)))

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]; i = up[i]
            return i
        seen = {}
        r = np.round(uv, 5)
        for p in me.polygons:
            for li in p.loop_indices:
                k = (me.loops[li].vertex_index, r[li, 0], r[li, 1])
                if k in seen:
                    a, b = root(seen[k]), root(p.index)
                    up[max(a, b)] = min(a, b)
                else:
                    seen[k] = p.index
        grp = {}
        for p in me.polygons:
            grp.setdefault(root(p.index), []).extend(p.loop_indices)
        isl += [(o, np.array(v)) for v in grp.values()]
    uvs = {o: E.get_uv(o) for o in objs}
    lo = np.array([uvs[o][v].min(0) for o, v in isl]); size = np.array([uvs[o][v].max(0) for o, v in isl]) - lo
    a, b, best = 200.0, 3000.0, None
    while b / a > 1.002:
        px = (a * b) ** 0.5
        z = np.ceil(size * px) + gap
        q = next((r for k in (z.max(1), z.min(1) * z.max(1), z.sum(1), z.min(1)) for r in [fit(z, PX - gap, np.argsort(-k, kind='stable'))] if r is not None), None)       # largest first, by several measures
        if q is None:
            b = px
        else:
            a, best = px, q
    px = a
    for (o, v), p0, s, (x, y, turned) in zip(isl, lo, size, best):
        uv = uvs[o][v] - p0
        if turned:
            uv = np.stack([s[1] - uv[:, 1], uv[:, 0]], 1)                         # a quarter turn (never mirrored)
        uvs[o][v] = (uv * px + gap / 2 + (x, y) + gap / 2) / PX
    for o in objs:
        E.set_uv(o, uvs[o])
    tot = sum(E.uv_area(o, uvs[o]) for o in objs)
    print(f'UV: {len(isl)} islands, {tot:.0%} of the atlas used, {px:.0f} px/m on the log')
    return round(px)


def purge(keep):
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.worlds, bpy.data.node_groups):
        for x in list(coll):
            if x != keep and (x.users == 0 or (coll is bpy.data.materials)):
                coll.remove(x)


def bake(group):
    """Build all pieces of the group, unwrap them into one square and bake them standing well apart. -> what build() said, the maps, px per metre"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    E.qn_gpu.use_gpu(sc)
    E.PX = PX
    made = []
    for n in qp06a.GROUPS[group]:
        d = qp06a.build(n)
        d['n'] = n
        for part in PARTS:
            for o in d.get(part, ()):
                E.triangulate(o); o['piece'], o['part'] = n, part
        made.append(d)
    objs = [o for d in made for part in PARTS for o in d.get(part, ())]
    px = unwrap(objs)
    me = bpy.data.meshes.new('AOGround'); me.from_pydata([(-60, -60, -.002), (60, -60, -.002), (60, 60, -.002), (-60, 60, -.002)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new('AOGround', me); sc.collection.objects.link(ground)
    sc.world = bpy.data.worlds.new('W'); sc.world.light_settings.distance = 0.4
    twin = []
    for i, d in enumerate(made):
        for part in PARTS:
            for o in d.get(part, ()):
                q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q)
                q.data.transform(Matrix.Translation((0, 7.0 * i, 0)) @ o.matrix_world); q.matrix_world = Matrix.Identity(4)
                twin.append(q); o.hide_render = True
    twin = E.join(twin, 'BakeTwin')
    name = f'QP06a_{group}'
    tex = C.bake_pbr_atlas([twin], ROOT.parent / 'tooling/bake-cache' / SET / name, prefix=name, size=2 * PX, samples=4, ao_samples=16, margin=12)
    bpy.data.objects.remove(ground, do_unlink=True); bpy.data.objects.remove(twin, do_unlink=True)
    E.fill_unbaked(tex)
    E.halve(tex)
    E.crisp(tex, 0.40, 0.25)
    grass = [o for d in made for o in d.get('grass', ())]
    if grass:
        E.open_ao(tex, grass, 0.80)
    mat = C.make_baked_pbr_material(f'M_{name}', tex)
    for o in objs:
        o.hide_render = False
        o.data.materials.clear(); o.data.materials.append(mat)
    return made, tex, px


def piece(d, tex, px, tmp):
    bpy.ops.wm.open_mainfile(filepath=str(tmp))
    sc = bpy.context.scene
    asset, grids = d['asset'], d['grids']
    mat = next(m for m in bpy.data.materials if m.name.startswith('M_QP06a_'))
    part = {}
    for o in list(sc.objects):
        if o.get('piece') == d['n']:
            part.setdefault(o['part'], []).append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    root = bpy.data.objects.new(asset, None); sc.collection.objects.link(root)
    lods, det = [], []
    for k, tag in (('main', ''), ('pole', '_Pole')):
        if k in part:
            pose = part[k][0].matrix_world.copy()
            for o in part[k]:
                o.matrix_world = Matrix.Identity(4)
            m = E.join(part[k], f'{asset}{tag}_LOD0')
            ls = [m] + E.grid_levels(m, grids, (0.50, 0.148))
            for i, o in enumerate(ls):
                o.name = o.data.name = f'{asset}{tag}_LOD{i}'
                E.drop(o)
                o.matrix_world = pose
            lods.append(ls)
    if 'grass' in part:
        g0 = E.join(part['grass'], f'{asset}_Detail_Grass_LOD0')
        det = [g0] + E.blade_levels(g0, grids)
        for i, g in enumerate(det):
            g.name = g.data.name = f'{asset}_Detail_Grass_LOD{i}'
            E.drop(g); E.ground_normals(g)
    if 'earth' in part:
        e0 = E.join(part['earth'], f'{asset}_Detail_Earth_LOD0')
        soil = [e0] + E.grid_levels(e0, grids, (0.50, 0.15))
        for i, g in enumerate(soil):
            g.name = g.data.name = f'{asset}_Detail_Earth_LOD{i}'
            E.drop(g)
        det += soil
    col = collision(f'{asset}_Collision', d['solid'])
    for o in [o for ls in lods for o in ls] + det + [col]:
        for key in [k for k in o.keys()]:
            del o[key]
        o.parent = root
    purge(mat)
    out = ROOT / 'art/exports' / SET / asset
    C.export_asset_bundle(
        asset_id=asset, name_zh=d['zh'], root_obj=root, lod0_objs=[l[0] for l in lods], lod1_objs=[l[1] for l in lods], lod2_objs=[l[2] for l in lods], detail_objs=det, col_obj=col,
        tex_paths=tex, tex_size=PX, min_tier='standard', origin_desc=d['origin'], note=d['note'], reference=d['ref'], export_dir=out, tex_dir=out.parent / 'Textures')
    p = out / 'model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    mi['texel_density_px_per_m'] = px
    mi['texel_density_across_the_grain_px_per_m'] = round(px * qp06a.FINE)
    mi.update(d['info'])
    sizes(mi, [l[0] for l in lods] + [o for o in det if o.name.endswith('_LOD0')])
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('QP06A_EXPORT', asset, json.dumps(mi['lod_totals']), mi['dimensions_m'])


def sizes(mi, objs):
    """What stands above the ground: the edge of the trodden earth goes on below it and is not counted (earth_below_ground_m says how far)."""
    pts = [(o.matrix_world @ v.co, '_Detail_Earth' in o.name) for o in objs for v in o.data.vertices]
    if any(e for _, e in pts):
        mi['earth_below_ground_m'] = qp06a.SKIRT
    pts = [p for p, e in pts if not e or p.z >= 0]
    lo, hi = [[round(f(p[i] for p in pts), 4) for i in range(3)] for f in (min, max)]
    mi.update(bounds_min_m=lo, bounds_max_m=hi, dimensions_m=[round(b - a, 4) for a, b in zip(lo, hi)])
    mi.pop('origin_x_centre_m', None)
    xc = (lo[0] + hi[0]) / 2
    if abs(xc) > 0.015:
        mi['origin_x_centre_m'] = round(xc, 4)
    if lo[2] > 0.01:
        mi['off_the_ground'] = True


def run(group):
    made, tex, px = bake(group)
    tmp = ROOT.parent / 'tooling/bake-cache' / SET / f'QP06a_{group}' / 'baked.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp), compress=False)
    keep = [{k: d[k] for k in ('n', 'asset', 'zh', 'origin', 'note', 'ref', 'info', 'solid', 'grids')} for d in made]
    for d in keep:
        piece(d, tex, px, tmp)


if __name__ == '__main__':
    run(sys.argv[sys.argv.index('--') + 1])
