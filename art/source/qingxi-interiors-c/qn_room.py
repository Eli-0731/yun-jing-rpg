"""Shared room assembly for the batch-two shops (QN03a tea house, QN04a pottery shop), after build_qn02a_layout.py.

A room script lists placements with put(asset, x, y, z, rot) and drop(asset, x, y, rot, z_from) and calls build():
  - put     places a piece where it says (walls, floors, roof, furniture on the floor);
  - drop    lets a small piece fall straight down from z_from onto whatever is already there (a table top, a tray,
            a sagging shelf board, the stove top) by ray-casting against the pieces placed before it, so nothing hovers
            or sinks however the shelf sags;
then writes <ID>_Layout.json (asset, files, final location, rotation; lights; the walkway check) and <ID>.blend (the
room assembled from the exported LOD0 pieces, for looking at; the game builds the room from the layout).
"""
from pathlib import Path
import json
import math
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / 'art/exports/qingxi-interiors-c'


class Room:
    def __init__(self, room_id):
        self.id = room_id
        self.P = []          # [asset, x, y, z, rot, drop_from or None]
        self.G = []          # batch three: the group each piece belongs to (Shell / Debris_Ruined / Debris_Cleaned), or None
        self.group = None

    def put(self, asset, x, y, z=0.0, rot=0.0):
        self.P.append([asset, round(x, 4), round(y, 4), round(z, 4), rot, None])
        self.G.append(self.group)

    def drop(self, asset, x, y, rot=0.0, z_from=2.4):
        self.P.append([asset, round(x, 4), round(y, 4), None, rot, z_from])
        self.G.append(self.group)


def files(asset):
    d = next(EXP.glob(f'*/{asset}'))
    return d


def model_info(asset):
    return json.loads((files(asset) / 'model_info.json').read_text(encoding='utf-8'))


def footprint(asset, x, y, rot):
    mi = model_info(asset)
    lo, hi = mi['bounds_min_m'], mi['bounds_max_m']
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = [(x + px * c - py * s, y + px * s + py * c) for px in (lo[0], hi[0]) for py in (lo[1], hi[1])]
    return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]


def _load(asset, i, root, sc, cache):
    # A full shop repeats many of the same vessels. Reuse their meshes
    # and texture datablocks, while retaining separate transforms.
    if asset in cache:
        pieces = [ob.copy() for ob in cache[asset]]
    else:
        blend = next(files(asset).glob(f'{asset}*.blend'))
        with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n.endswith('_LOD0')]
        pieces = [ob for ob in dst.objects if ob is not None]
        if not pieces:
            raise ValueError(f'No LOD0 geometry in {blend}')
        cache[asset] = pieces
    holder = bpy.data.objects.new(f'{asset}_{i:02d}', None)
    sc.collection.objects.link(holder)
    holder.parent = root
    objs = []
    for o in pieces:
        if o is None:
            continue
        sc.collection.objects.link(o)
        o.parent = holder
        o.matrix_parent_inverse = Matrix.Identity(4)
        objs.append(o)
    return holder, objs


def _settle(holder, pieces, support, trees, most=.008):
    """A centre ray can land in a weave gap or below a bowed board's high point.
    Fit the actual foot against its support, to within a tenth of a millimetre.
    """
    def surface(o, matrix):
        return BVHTree.FromPolygons([matrix @ v.co for v in o.data.vertices],
                                    [p.vertices[:] for p in o.data.polygons])
    if support not in trees:
        trees[support] = surface(support, support.matrix_world)
    base = trees[support]
    mat = holder.matrix_basis
    world = [(ob, mat @ ob.matrix_basis) for ob in pieces]

    def overlaps(dz):
        lift = Matrix.Translation((0, 0, dz))
        return any(base.overlap(surface(ob, lift @ m)) for ob, m in world)

    if not overlaps(0):
        return
    low, high = 0.0, most
    if overlaps(high):
        raise ValueError(f'Check placement of {holder.name} on {support.name} at {tuple(round(v, 3) for v in holder.location)}')
    while high - low > .0001:
        mid = (low + high) * .5
        if overlaps(mid):
            low = mid
        else:
            high = mid
    holder.location.z = round(holder.location.z + high + .0002, 4)


def build(room, lights, walk_fn, out_dir, extra=None, walk_ignore=()):
    """Assemble, resolve the drops, check the walkways (walk_fn(fps) -> dict of named rects), write layout + blend.
    walk_ignore: asset prefixes that lie flat on the floor and never block a walkway (litter, low grass)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new(room.id, None)
    sc.collection.objects.link(root)
    cache, trees = {}, {}
    for i, p in enumerate(room.P):
        a, x, y, z, r, z_from = p
        if z_from is not None:
            # Cast before linking the next vessel; a hidden copy must not
            # become its own support.
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, Vector((x, y, z_from)), Vector((0, 0, -1)))
            if not hit or loc.z < .03:   # down a gap between two slats: take the highest slat close by
                near = [sc.ray_cast(dg, Vector((x + dx, y + dy, z_from)), Vector((0, 0, -1))) for dx in (-.03, 0, .03) for dy in (-.04, -.02, .02, .04)]
                near = [h for h in near if h[0] and h[1].z > .03]
                if near:
                    hit, loc, _n, _i, ob, _m = max(near, key=lambda h: h[1].z)
            if not hit or loc.z < .03:
                raise ValueError(f'{a} has no support at {x},{y}')
            if room.id.startswith('QN04a') and a.startswith('QN04c_') and not ob.name.startswith(('QN04b_Shelf', 'QN04c_Stack')):   # r3: a pot may stand on a plate stack
                raise ValueError(f'{a} missed shelf at {x},{y}: {ob.name}')
            mi = model_info(a)
            z = round((loc.z if hit else 0.0) - mi['bounds_min_m'][2] + 0.0004, 4)   # 0.4 mm proud: resting, not sunk
            p[3] = z
            p.append(ob.name if hit else None)
        holder, objs = _load(a,i,root,sc,cache)
        holder.rotation_euler = (0,0,math.radians(r))
        holder.location = (x, y, z)
        if z_from is not None:
            _settle(holder, objs, ob, trees, getattr(room, 'settle', .008))
            p[3] = round(holder.location.z, 4)
        g = room.G[i] if i < len(room.G) else None
        if g:   # each group in its own collection, so the game (or a look in Blender) can switch one off
            col = bpy.data.collections.get(g) or bpy.data.collections.new(g)
            if col.name not in sc.collection.children:
                sc.collection.children.link(col)
            for o in [holder] + objs:
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                col.objects.link(o)
    for k, v in lights.items():
        e = bpy.data.objects.new(k, None)
        e.empty_display_type = 'SPHERE'
        e.empty_display_size = 0.15
        e.location = v
        e.parent = root
        sc.collection.objects.link(e)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / f'{room.id}.blend'))

    shell = ('QN01_', 'QN03a_PlankBay', 'QN04a_UpperFloor', 'QN05a_Frontage', 'QN06_RoofBroken', 'QN06_Wall_', 'QN05a_Wall_', 'QN05a_Roof', 'QN05a_Floor', 'QN06_FloorLitter', 'QN07_FloorSwept')   # the room itself, not furniture in the way (the stair is)
    floor_items = [p for p in room.P if not p[0].startswith(shell) and not p[0].endswith('_FloorGrit') and p[3] < 0.5 and p[5] is None
                   and not (walk_ignore and p[0].startswith(tuple(walk_ignore)))]
    fps = {f'{a}@{x},{y}': footprint(a, x, y, r) for a, x, y, z, r, *_ in floor_items}
    walk = walk_fn(fps)
    for v in walk.values():
        x0, y0, x1, y1 = v['rect_m']
        v['size_m'] = [round(x1 - x0, 3), round(y1 - y0, 3)]
        v['blocked_by'] = [k for k, (a, b, c, d) in fps.items() if a < x1 and c > x0 and b < y1 and d > y0]
        v['width_m'] = v['size_m'][0 if v['width_axis'] == 'x' else 1]
        v['pass'] = not v['blocked_by'] and v['width_m'] >= 0.9 - 1e-6

    def f(a):
        d = files(a)
        return {k: str((d / n).relative_to(ROOT)).replace('\\', '/') for k, n in
                (('fbx', next(d.glob('*.fbx')).name), ('glb', next(d.glob('*.glb')).name))}
    layout = {
        'asset': room.id,
        'units': 'metres, Blender Z up; rotation is about Z in degrees, counter-clockwise seen from above',
        'pieces': [dict({'asset': a, 'files': f(a), 'location_m': [x, y, z], 'rotation_z_deg': r},
                        **({'group': room.G[i]} if i < len(room.G) and room.G[i] else {}),
                        **({'rests_on': rest[0].rsplit('_LOD0', 1)[0] if rest and rest[0] else 'floor', 'dropped': True} if z_from is not None else {}))
                   for i, (a, x, y, z, r, z_from, *rest) in enumerate(room.P)],
        'lights': {k: {'location_m': [round(c, 3) for c in v], 'kind': 'window daylight' if ('Window' in k or 'Door' in k or 'Front' in k)
                       else ('sun through the roof hole' if 'Hole' in k else ('fire glow' if 'Fire' in k else 'oil lamp'))} for k, v in lights.items()},
        'walkways': walk,
    }
    layout.update(extra or {})
    (out_dir / f'{room.id}_Layout.json').write_text(json.dumps(layout, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('WALKWAYS', json.dumps({k: (v['width_m'], v['pass'], v['blocked_by']) for k, v in walk.items()}, ensure_ascii=False))
    return layout
