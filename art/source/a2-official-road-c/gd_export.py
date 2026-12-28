"""Export one piece of the A2 official-road set (C, 12/21 pack): build, bake one atlas per material group, LOD1/LOD2, collision, files.

  blender -b --factory-startup -P art/source/a2-official-road-c/gd_export.py -- <module> [preview|export]

The module's build() returns a dict:
  asset       GDxx_Name                         name_zh, note, origin, reference
  groups      {group: [objects]}                each group becomes one material M_<asset>_<group> with its own atlas
  atlas       {group: px}                       (2048 unless given)
  explicit    {group: object}                   a mesh whose 'BakeUV' the builder wrote itself (thousands of tiles sharing a few baked
                                                ones); FACE attribute 'master' = 1 marks the faces that are baked
  explicit_lod {group: (lod1 object, lod2 object)}   hand-made LODs of it, on the same UVs
  lod_make    {group: function(baked LOD0 object) -> (lod1 object, lod2 object)}   instead of the decimator
  region      {group: (x0, y0, size)}           the square of the atlas left for the group's other parts
  detail      {tag: [objects]}                  small extras, own objects <asset>_Detail_<tag>_LOD0..2, first group in 'detail_group'
  detail_lod  {tag: function(LOD0 object) -> (lod1 object, lod2 object)}   instead of the decimator
  boxes       [(lo, hi)]                        collision boxes
  blades      (tag, ...)                        details made of grass blades: normals turned up like the ground's
  lod_ratio   {group: (LOD1, LOD2)}             (0.5, 0.15) unless given;  lod_sharp {group: degrees}: hard edges for its LODs
  uv_plan     {group: metres}                   the builder laid the whole atlas out itself, on a square this wide: nothing is packed
  sharpen     {group: 0-1}                      light unsharp mask on the baked albedo
  sharpen_normal {group: 0-1}                   the same on the slopes of the baked normal map
  ao_floor    {group: value}                    the darkest its AO may get (0-1)
  ao_lift     {group: value}                    the same, but the shades above it are kept apart (straw under straw)
  ao_ground   z                                 the ground's height while AO is baked (-0.002; lower for a piece sunk into it)
  sockets     {name: (x, y, z)}                 empties under the root: where something else is hung (a lamp post's lantern)
A part that repeats (a rafter, a board) can share the atlas space of another: o['uv_master'] = the name of a part made by the same
function with the same segment counts; only the master is baked.

Bake intermediates go to workspaces/tooling/bake-cache, outside the repo. The scans are read from workspaces/tooling/textures (qn_scan).
"""
from pathlib import Path
import importlib
import json
import math
import shutil
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, HERE.parent / 'qingxi-interiors-c', ROOT / 'docs/standards/material-kit'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import build_qn02d_common as C   # noqa: E402   bake passes, baked material, decimated LODs, file export
import qn_gpu                    # noqa: E402

SET = 'a2-official-road-c'
CACHE = ROOT.parent / 'tooling' / 'bake-cache' / SET


def sel(objs, active=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


def join(objs, name):
    if len(objs) > 1:
        sel(objs)
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active if len(objs) > 1 else objs[0]
    o.name = o.data.name = name
    return o


def flatten(objs):
    """Apply modifiers and transforms: every mesh in world space, no parents."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    new = {o: bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg) for o in objs}
    for o, me in new.items():
        mw = o.matrix_world.copy()
        o.modifiers.clear()
        o.parent = None
        o.data = me
        me.transform(mw)
        if mw.determinant() < 0:
            me.flip_normals()
        o.matrix_world.identity()
    bpy.context.view_layer.update()


def loops_uv(o):
    a = np.empty(len(o.data.loops) * 2, np.float32)
    o.data.uv_layers['BakeUV'].data.foreach_get('uv', a)
    return a.reshape(-1, 2)


def set_loops_uv(o, a):
    o.data.uv_layers['BakeUV'].data.foreach_set('uv', a.astype(np.float32).ravel())


def area_uv(o, uv, keep=None):
    a = 0.0
    for p in o.data.polygons:
        if keep is None or keep[p.index]:
            q = uv[list(p.loop_indices)]
            a += abs(sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))) / 2
    return a


def baked_faces(o):
    at = o.data.attributes.get('master')
    return np.array([a.value > 0.5 for a in at.data]) if at is not None else np.ones(len(o.data.polygons), bool)


def unwrap(objs, region, px, plan=None):
    """Lay the masters out in metres (the builder's own strips, or smart project), so they share one texel density, and pack them into the
    region. Copies take their master's UVs; repeated units ('uv_unit') take one of the baked units' UVs."""
    for o in objs:
        if 'BakeUV' not in o.data.uv_layers:
            o.data.uv_layers.new(name='BakeUV')
            o['uv_ready'] = 0
        o.data.uv_layers.active = o.data.uv_layers['BakeUV']
    masters = [o for o in objs if not o.get('uv_master')]
    keep = {o.name: baked_faces(o) for o in masters}

    def pick(o):
        for w in ('vertices', 'edges'):
            getattr(o.data, w).foreach_set('select', [False] * len(getattr(o.data, w)))
        k = keep[o.name]
        o.data.polygons.foreach_set('select', k)
        for p in o.data.polygons:
            if k[p.index]:
                for v in p.vertices:
                    o.data.vertices[v].select = True
    for o in masters:
        pick(o)
    smart = [o for o in masters if not o.get('uv_ready')]
    ts = bpy.context.scene.tool_settings
    ts.mesh_select_mode = (False, False, True)
    if smart:
        sel(smart)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.002, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in smart:
            uv, k = loops_uv(o), keep[o.name]
            a3 = sum(p.area for p in o.data.polygons if k[p.index])
            set_loops_uv(o, uv * math.sqrt(a3 / max(area_uv(o, uv, k), 1e-12)))
    for o in masters:   # 'uv_small' (FACE): hidden faces get less than their share
        at = o.data.attributes.get('uv_small')
        if at is None:
            continue
        uv = o.data.uv_layers['BakeUV'].data
        for poly, val in zip(o.data.polygons, at.data):
            if 0 < val.value < 1:
                for li in poly.loop_indices:
                    uv[li].uv = uv[li].uv * val.value
    x0, y0, s = region
    if plan:
        for o in masters:
            assert o.get('uv_ready'), o.name
            set_loops_uv(o, loops_uv(o) / plan)
    sel(masters)
    bpy.ops.object.mode_set(mode='EDIT')
    ts.use_uv_select_sync = True
    if not plan:
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=3.0 / (px * s), shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    a3 = auv = 0.0
    for o in masters:
        uv, k = loops_uv(o), keep[o.name]
        on = np.repeat(k, [p.loop_total for p in o.data.polygons])
        assert uv[on].min() > -1e-3 and uv[on].max() < 1.001, f'{o.name}: UV outside 0-1'
        uv = np.clip(uv, 0, 1) * s + np.array([x0, y0])
        n = o.get('uv_unit')
        if n:
            pk = list(o['uv_pick'])
            uv = np.concatenate([uv[i * n:(i + 1) * n] for i in pk])
        set_loops_uv(o, uv)
        auv += area_uv(o, uv, k)
        sm = o.data.attributes.get('uv_small')
        a3 += sum(p.area * (sm.data[p.index].value ** 2 if sm else 1.0) for p in o.data.polygons if k[p.index])
    print(f'UV {len(masters)} masters, {len(objs) - len(masters)} copies: {a3:.1f} m2 baked, {math.sqrt(auv / a3) * px:.0f} px/m, region filled {auv / s / s:.0%}')
    by = {o.name: o for o in objs}
    for o in objs:
        m = o.get('uv_master')
        if m:
            src = by[m]
            assert len(src.data.loops) == len(o.data.loops), f'{o.name} does not match its master {m}'
            set_loops_uv(o, loops_uv(src))
            o['copy'] = 1
    return masters


def shift_copies(objs, d):
    """Copies wait two tiles to the right while their masters are baked."""
    for o in objs:
        if o.get('copy'):
            set_loops_uv(o, loops_uv(o) + np.array([d, 0.0]))
        at = o.data.attributes.get('master')
        if at is not None and not o.get('copy'):
            uv = loops_uv(o)
            for p, v in zip(o.data.polygons, at.data):
                if v.value < 0.5:
                    for li in p.loop_indices:
                        uv[li][0] += d
            set_loops_uv(o, uv)


def fill_unbaked(tex):
    """Texels no island covers stay black after the bake; a face smaller than a texel then shows black. Fill them from round about."""
    ims = {}
    for k in ('Albedo', 'Normal', 'ORM', 'MaskURP'):
        im = bpy.data.images.load(str(tex[k]), check_existing=False)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
        ims[k] = (im, a.reshape(h, w, 4))
    ok = ims['ORM'][1][:, :, 1] > 0.004
    for k, (im, a) in ims.items():
        lv = [(a * ok[..., None], ok.astype(np.float32))]
        while lv[-1][1].shape[0] > 1:
            c, w = lv[-1]
            n = c.shape[0] // 2
            c, w = c.reshape(n, 2, n, 2, 4).sum((1, 3)), w.reshape(n, 2, n, 2).sum((1, 3))
            q = np.maximum(w, 1e-9)[..., None]
            lv.append((c / q * (w > 0)[..., None], (w > 0).astype(np.float32)))
        out = lv[-1][0]
        for c, w in lv[-2::-1]:
            up = out.repeat(2, 0).repeat(2, 1)
            out = np.where(w[..., None] > 0, c, up)
        im.pixels.foreach_set(np.clip(out, 0, 1).astype(np.float32).ravel())
        im.filepath_raw = str(tex[k]); im.file_format = 'PNG'; im.save()
        bpy.data.images.remove(im)
    print(f'FILLED {100 * (1 - ok.mean()):.1f}% of {Path(tex["Albedo"]).name}')


def ao_boxes(objs):
    """Parts whose own baked AO misleads carry o['ao_min']: [(u0, v0, u1, v1, ao_min)] of their patches in the atlas."""
    out = []
    for o in objs:
        if o.get('ao_min') and not o.get('copy'):
            uv, n = loops_uv(o), o.get('uv_unit')
            for q in ([uv[i * n:(i + 1) * n] for i in sorted(set(o['uv_pick']))] if n else [uv[list(p.loop_indices)] for p in o.data.polygons]):
                out.append((*q.min(0), *q.max(0), o['ao_min']))
    return out


def open_ao(tex, boxes, lift=False):
    for k, ch in (('ORM', 0), ('MaskURP', 1)):
        im = bpy.data.images.load(str(tex[k]), check_existing=False)
        im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
        w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
        for u0, v0, u1, v1, ao in boxes:
            q = a[max(0, int(v0 * h) - 2):int(v1 * h) + 3, max(0, int(u0 * w) - 2):int(u1 * w) + 3, ch]
            if lift:
                q[:] = ao + (1 - ao) * q
            else:
                np.maximum(q, ao, out=q)
        im.pixels.foreach_set(a.ravel()); im.filepath_raw = str(tex[k]); im.file_format = 'PNG'; im.save()
        bpy.data.images.remove(im)


def sharpen(path, k):
    """Unsharp mask over one texel: gives fine grain back what averaging it into texels took."""
    im = bpy.data.images.load(str(path), check_existing=False)
    im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    c = a[..., :3]
    b = c
    for ax in (0, 1):
        b = 0.25 * np.roll(b, 1, ax) + 0.5 * b + 0.25 * np.roll(b, -1, ax)
    a[..., :3] = np.clip(c + k * (c - b), 0, 1)
    im.pixels.foreach_set(a.ravel()); im.filepath_raw = str(path); im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)


def sharpen_normal(path, k):
    """The bake levels relief that is only a few texels wide; its slopes are brought out again and every normal made unit length."""
    im = bpy.data.images.load(str(path), check_existing=False)
    im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    c = a[..., :2] * 2 - 1
    b = c
    for r in (1, 2):
        for ax in (0, 1):
            b = 0.25 * np.roll(b, r, ax) + 0.5 * b + 0.25 * np.roll(b, -r, ax)
    c = c + k * (c - b)
    c *= np.minimum(1.0, 0.92 / np.maximum(np.linalg.norm(c, axis=2), 1e-6))[..., None]
    a[..., :2] = c * 0.5 + 0.5
    a[..., 2] = np.sqrt(1 - (c * c).sum(2)) * 0.5 + 0.5
    im.pixels.foreach_set(a.ravel()); im.filepath_raw = str(path); im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)


def ground_normals(o, up=0.75):
    me = o.data
    me.normals_split_custom_set([tuple((p.normal * (1 - up) + Vector((0, 0, up))).normalized()) for p in me.polygons for _ in p.loop_indices])


def drop_attrs(o):
    for l in [l.name for l in o.data.uv_layers if l.name != 'BakeUV']:
        o.data.uv_layers.remove(o.data.uv_layers[l])
    for a in [a.name for a in o.data.attributes if not a.is_internal and not a.is_required and a.name not in ('BakeUV', 'thinned', 'sharp_face', 'sharp_edge', 'material_index')
              and a.name not in {l.name for l in o.data.uv_layers}]:
        o.data.attributes.remove(o.data.attributes[a])


def thin_lod(o):
    """LOD2 of an object made of one part over and over (roof tiles, ridge caps): instead of a collapse, which turns their round backs into points,
    neighbouring strips of every part are merged. o['lod2'] = json {"faces": n of one part, "merge": [[face, face, ...], ...], "lip": [...]}
    (the front edge, which stays hard), "flat": [faces kept as they are]. Same UVs."""
    spec, me = json.loads(o['lod2']), o.data
    uv, n = loops_uv(o), spec['faces']
    assert len(me.polygons) % n == 0, o.name

    def poly(i):
        return [(me.vertices[me.loops[l].vertex_index].co.copy(), tuple(uv[l])) for l in me.polygons[i].loop_indices]

    def merge(A, B):
        near = lambda c, P: next((q for q in P if (q[0] - c[0]).length < 1e-5), None)
        for i in range(4):
            if near(A[i], B) and near(A[(i + 1) % 4], B):
                j = next(j for j in range(4) if near(B[j], A) and near(B[(j + 1) % 4], A))
                for c in (A[i], A[(i + 1) % 4]):
                    assert math.dist(c[1], near(c, B)[1]) < 2e-3, f'{o.name}: a UV seam between merged strips'
                return [A[(i + 2) % 4], A[(i + 3) % 4], B[(j + 2) % 4], B[(j + 3) % 4]]
        raise ValueError(f'{o.name}: merged faces do not touch')
    vs, fs, us = [], [], []
    for u in range(0, len(me.polygons), n):
        at = {}
        for lip, group in [(0, g) for g in spec['merge']] + [(1, g) for g in spec['lip']] + [(2 + i, [i]) for i in spec.get('flat', ())]:
            ps = [poly(u + i) for i in group]
            while len(ps) > 1:
                ps = [merge(a, b) for a, b in zip(ps[::2], ps[1::2])]
            f = []
            for co, t in ps[0]:
                k = (lip, *(round(c, 5) for c in co))
                if k not in at:
                    at[k] = len(vs); vs.append(tuple(co))
                f.append(at[k]); us.append(t)
            fs.append(f)
    m = bpy.data.meshes.new(o.name + '_L2')
    m.from_pydata(vs, [], fs)
    m.uv_layers.new(name='BakeUV').data.foreach_set('uv', np.array(us, np.float32).ravel())
    m.polygons.foreach_set('use_smooth', [True] * len(fs))
    m.update()
    x = bpy.data.objects.new(o.name + '_L2', m)
    bpy.context.scene.collection.objects.link(x)
    x.hide_render = True
    me.attributes.new('thinned', 'FLOAT', 'FACE').data.foreach_set('value', np.ones(len(me.polygons), np.float32))
    return x


def boxes_mesh(name, boxes):
    bm = bmesh.new()
    for lo, hi in boxes:
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']:
            v.co = [(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.display_type = 'WIRE'
    return o


def ao_ground(z=-0.002):
    """The ground the piece will stand on, only there while the AO is baked."""
    me = bpy.data.meshes.new('AOGround')
    me.from_pydata([(-20, -20, z), (20, -20, z), (20, 20, z), (-20, 20, z)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new('AOGround', me)
    bpy.context.scene.collection.objects.link(o)
    return o


def run(mod_name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = importlib.import_module(mod_name).build()
    asset, sc = d['asset'], bpy.context.scene
    groups = dict(d['groups'])
    details = d.get('detail', {})
    exp, elod = d.get('explicit', {}), d.get('explicit_lod', {})
    hand = [o for t in elod.values() for o in t]
    everything = [o for v in groups.values() for o in v] + [o for v in details.values() for o in v] + list(exp.values()) + hand
    for o in hand:
        o.hide_render = False
    flatten(everything)
    for o in [o for o in sc.objects if o.type == 'EMPTY' or (o.type == 'MESH' and o not in everything)]:
        bpy.data.objects.remove(o, do_unlink=True)
    out = ROOT / 'art/exports' / SET / asset
    prev = ROOT / 'art/previews' / SET / asset
    out.mkdir(parents=True, exist_ok=True); prev.mkdir(parents=True, exist_ok=True)
    for o in hand:
        o.hide_render = True
    ground = ao_ground(d.get('ao_ground', -0.002))
    sc.world = sc.world or bpy.data.worlds.new('W')
    sc.world.light_settings.distance = d.get('ao_distance', 0.6)
    texs, lod0, lod1, lod2, det, res = {}, [], [], [], [], {}
    baked, thin = {}, {}
    for g, objs in list(groups.items()):
        px = d.get('atlas', {}).get(g, 2048)
        unwrap(objs + [o for t, v in details.items() if d['detail_group'][t] == g for o in v], d.get('region', {}).get(g, (0.0, 0.0, 1.0)), px, d.get('uv_plan', {}).get(g))
        boxes = ao_boxes(objs + [o for t, v in details.items() if d['detail_group'][t] == g for o in v])
        thin[g] = [thin_lod(o) for o in objs if o.get('lod2')]
        # one object to bake instead of a hundred (every object costs a scene sync per pass)
        copies = [o for o in objs if o.get('copy')]
        first = [o for o in objs if not o.get('copy')]
        if any(o.data.attributes.get('master') for o in first):   # joined with repeated parts, a plain part is all master
            for o in first:
                if not o.data.attributes.get('master'):
                    o.data.attributes.new('master', 'FLOAT', 'FACE').data.foreach_set('value', np.ones(len(o.data.polygons), np.float32))
        objs = [join(first, f'{g}_masters')]
        objs[0]['copy'] = 0
        if copies:
            objs.append(join(copies, f'{g}_copies')); objs[1]['copy'] = 1
        groups[g] = objs
        mine = objs + ([exp[g]] if g in exp else []) + [o for t, v in details.items() if d['detail_group'][t] == g for o in v]
        shift_copies(mine, 2.0)
        for o in mine:
            o.data.uv_layers.active = o.data.uv_layers['BakeUV']
        bake = [o for o in mine if not o.get('copy')]
        tex = C.bake_pbr_atlas(bake, CACHE / asset / g, prefix=f'{asset}_{g}', size=px, samples=16, ao_samples=48, margin=6)
        fill_unbaked(tex)
        if g in d.get('sharpen', {}):
            sharpen(tex['Albedo'], d['sharpen'][g])
        if g in d.get('sharpen_normal', {}):
            sharpen_normal(tex['Normal'], d['sharpen_normal'][g])
        shift_copies(mine, -2.0)
        if g in d.get('ao_floor', {}):
            boxes.append((0, 0, 1, 1, d['ao_floor'][g]))
        if boxes:
            open_ao(tex, boxes)
        if g in d.get('ao_lift', {}):
            open_ao(tex, [(0, 0, 1, 1, d['ao_lift'][g])], lift=True)
        baked[g] = tex
    bpy.data.objects.remove(ground, do_unlink=True)
    root = bpy.data.objects.new(asset, None)
    sc.collection.objects.link(root)
    mats = {}
    for g, tex in baked.items():
        for k, p in tex.items():
            texs[f'{g}_{k}'] = p
            res[Path(p).name] = d.get('atlas', {}).get(g, 2048)
        mats[g] = C.make_baked_pbr_material(f'M_{asset}_{g}', tex)
    t = {0: [], 1: [], 2: []}
    for g, objs in groups.items():
        for o in objs + ([exp[g]] if g in exp else []) + list(elod.get(g, ())):
            drop_attrs(o)
            o.data.materials.clear(); o.data.materials.append(mats[g])
        m = join(objs, f'{asset}_{g}_LOD0')
        r1, r2 = d.get('lod_ratio', {}).get(g, (0.5, 0.15))
        if g in d.get('lod_make', {}):
            l1, l2 = d['lod_make'][g](m)
        elif thin[g]:   # the merged tiles count towards LOD2's share, the rest is collapsed a little further
            tri = lambda o, on=None: sum(len(p.vertices) - 2 for i, p in enumerate(o.data.polygons) if on is None or on[i])
            flag = [v.value > 0.5 for v in m.data.attributes['thinned'].data]
            m.data.attributes.remove(m.data.attributes['thinned'])
            rest = m.copy(); rest.data = m.data.copy(); sc.collection.objects.link(rest)
            bm = bmesh.new(); bm.from_mesh(rest.data); bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i, v in enumerate(flag) if v], context='FACES')
            bm.to_mesh(rest.data); bm.free()
            r2 = (r2 * tri(m) - sum(tri(o) for o in thin[g])) / tri(rest)
            print(f'LOD2 {g}: merged parts {sum(tri(o) for o in thin[g])} tris, the rest at {r2:.3f}')
            l1, l2 = C.make_decimated_lod(m, f'{g}_L1', r1), C.make_decimated_lod(rest, f'{g}_L2', r2)
            bpy.data.objects.remove(rest, do_unlink=True)
            for o in thin[g]:
                o.hide_render = False
                o.data.materials.append(mats[g])
            l2 = join([l2] + thin[g], f'{g}_L2')
        else:
            l1, l2 = C.make_decimated_lod(m, f'{g}_L1', r1), C.make_decimated_lod(m, f'{g}_L2', r2)
        if g in d.get('lod_sharp', {}):   # flat tops stay flat when their worn rims are gone
            for o in (l1, l2):
                o.data.set_sharp_from_angle(angle=math.radians(d['lod_sharp'][g]))
        t[0].append(m); t[1].append(l1); t[2].append(l2)
        if g in exp:
            t[0].append(exp[g])
            for k, o in enumerate(elod[g]):
                o.hide_render = False
                t[k + 1].append(o)
    lods = [join(t[k], f'{asset}_LOD{k}') for k in range(3)]
    for tag, objs in details.items():
        for o in objs:
            drop_attrs(o)
            o.data.materials.clear(); o.data.materials.append(mats[d['detail_group'][tag]])
        m = join(objs, f'{asset}_Detail_{tag}_LOD0')
        if tag in d.get('detail_lod', {}):
            det += [m, *d['detail_lod'][tag](m)]
            for k in (1, 2):
                o = det[k - 3]; o.name = o.data.name = f'{asset}_Detail_{tag}_LOD{k}'
        else:
            det += [m, C.make_decimated_lod(m, f'{asset}_Detail_{tag}_LOD1', 0.5), C.make_decimated_lod(m, f'{asset}_Detail_{tag}_LOD2', 0.15)]
        if tag in d.get('blades', ()):
            for o in det[-3:]:
                ground_normals(o)
    col = boxes_mesh(f'{asset}_Collision', d['boxes'])
    for o in lods + det + [col]:
        o.parent = root
    socks = []
    for name, at in d.get('sockets', {}).items():
        e = bpy.data.objects.new(name, None)
        sc.collection.objects.link(e)
        e.empty_display_size, e.location, e.parent = 0.06, at, root
        socks.append(e)
    for im in list(bpy.data.images):   # nothing but the baked maps may travel in the .blend
        if im.users == 0 or (im.packed_file and im.is_float):
            bpy.data.images.remove(im)
    for m in list(bpy.data.materials):
        if m.name not in {x.name for x in mats.values()}:
            bpy.data.materials.remove(m)
    for coll in (bpy.data.images, bpy.data.meshes):
        for x in list(coll):
            if x.users == 0:
                coll.remove(x)
    for f in out.glob(f'{asset}*.png'):
        f.unlink()
    info = C.export_asset_bundle(
        asset_id=asset, name_zh=d['name_zh'], root_obj=root, lod0_objs=[lods[0]], lod1_objs=[lods[1]], lod2_objs=[lods[2]],
        detail_objs=det, col_obj=col, tex_paths=texs, tex_size=2048, min_tier='standard', origin_desc=d['origin'], note=d['note'],
        reference=d['reference'], export_dir=out)
    if socks:   # the common exporter knows meshes only: write both files once more with the empties
        sel([root] + lods + det + [col] + socks, root)
        bpy.ops.export_scene.fbx(filepath=str(out / f'{asset}.fbx'), use_selection=True, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                                 object_types={'EMPTY', 'MESH'}, mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False)
        bpy.ops.export_scene.gltf(filepath=str(out / f'{asset}.glb'), export_format='GLB', use_selection=True, export_apply=True, export_materials='EXPORT', export_yup=True)
    p = out / 'model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    mi['texture_resolution_px'] = {k: [v, v] for k, v in sorted(res.items())}
    mi['texture_size_px'] = {g: d.get('atlas', {}).get(g, 2048) for g in groups}
    xc = (mi['bounds_min_m'][0] + mi['bounds_max_m'][0]) / 2
    if abs(xc) > 0.015:   # the origin is the foot of the post, not the middle of its box
        mi['origin_x_centre_m'] = round(xc, 4)
    mi.update(d.get('info', {}))
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('GD_EXPORT', asset, json.dumps(info['lod_totals']), info['dimensions_m'])


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    run(a[0])
