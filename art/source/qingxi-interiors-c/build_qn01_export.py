"""QN01 room-shell kit: build each module (build_qn01.py), bake one atlas, LOD1/LOD2, collision, export.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn01_export.py -- QN01_Wall_Solid_Old [more IDs]

Atlas per piece: 2048 (walls, corners, floors, doors, roofs: bigger than a person), 1024 (windows).
Doors: the frame is <ID>_LOD0; each leaf is <ID>_LeafL_LOD0 / <ID>_LeafR_LOD0 with its origin on its hinge (swings +Y).
Collision: boxes that follow the openings (a doorway or window hole stays open); doors include the closed leaves;
the roof frame is overhead and has none (model_info collision: false).
Bake intermediates go to workspaces/tooling/bake-cache, outside the repo.
"""
from pathlib import Path
import json
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.argv = [a for a in sys.argv]   # build_qn01 reads '--' args only in main()
import build_qn01 as qb   # noqa: E402
from build_qn02d_common import (   # noqa: E402
    TOOLING_ROOT, REPO_ROOT, ensure_uv_non_overlapping, bake_pbr_atlas, make_baked_pbr_material,
    make_decimated_lod, render_quick_view, export_asset_bundle,
)

EXPORT = REPO_ROOT / 'art/exports/qingxi-interiors-c/QN01'
PREV = REPO_ROOT / 'art/previews/qingxi-interiors-c/QN01'
TEX = TOOLING_ROOT / 'bake-cache/qingxi-interiors-c/QN01'
PREV.mkdir(parents=True, exist_ok=True)

NAME_ZH = {
    'QN01_Wall_Solid_Old': '實牆段（舊）', 'QN01_Wall_Solid_New': '實牆段（較新）',
    'QN01_Wall_Half_Old': '半段實牆（舊，0.5 m）', 'QN01_Wall_Half_New': '半段實牆（較新，0.5 m）',
    'QN01_Wall_Window_Old': '窗洞牆段（舊）', 'QN01_Wall_Window_New': '窗洞牆段（較新）',
    'QN01_Wall_Door_Old': '門洞牆段（舊，2 m）', 'QN01_Wall_Door_New': '門洞牆段（較新，2 m）',
    'QN01_Wall_Corner_Old': '牆角（舊）', 'QN01_Wall_Corner_New': '牆角（較新）',
    'QN01_Floor_Flagstone': '舊石板地（2 × 2 m，走道款）', 'QN01_Floor_Flagstone_Edge': '舊石板地（2 × 2 m，靠牆款：一邊積灰）',
    'QN01_Floor_Flagstone_Corner': '舊石板地（2 × 2 m，牆角款：兩邊積灰）', 'QN01_Floor_PackedEarth': '壓實泥地（2 × 2 m）',
    'QN01_Door_A': '雙扇木門 A（拼板鐵箍）', 'QN01_Door_B': '雙扇木門 B（框板通氣格）',
    'QN01_Window_A': '木格窗 A（步步錦）', 'QN01_Window_B': '木格窗 B（直欞）',
    'QN01_Roof_8x6': '屋架與瓦底（8 × 6 m）', 'QN01_Roof_9x6': '屋架與瓦底（9 × 6 m）',
    'QN01_Wall_Solid_SootR': '灶後實牆（較新，燻黑，茶屋 x 3.0）', 'QN01_Wall_Solid_SootL': '灶後實牆（較新，燻黑，茶屋 x 2.0）',
    'QN01_Wall_Corner_Soot': '灶旁牆角（較新，燻黑，茶屋右後角）',
}
REF = {'Door': 'door-three-view-cand-3.png', 'Window': 'window-three-view-cand-3.png', 'Roof': 'truss-three-view-cand-2.png',
       'Wall': 'wall-three-view-cand-1.png', 'Floor': 'QN02a/shell-scene-01.png'}


def boxes_mesh(name, boxes):
    bm = bmesh.new()
    for lo, hi in boxes:
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']:
            v.co = Vector([(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.display_type = 'WIRE'
    return o


def collision_boxes(item, bounds):
    lo, hi = bounds
    t = 0.175
    if item.startswith('QN01_Wall_Solid'):
        return [((-0.5, -t, 0), (0.5, t, 3.2))]
    if item.startswith('QN01_Wall_Half'):
        return [((-0.25, -t, 0), (0.25, t, 3.2))]
    if item.startswith('QN01_Wall_Window'):
        return [((-0.5, -t, 0), (-0.45, t, 3.2)), ((0.45, -t, 0), (0.5, t, 3.2)),
                ((-0.45, -t, 0), (0.45, t, 1.0)), ((-0.45, -t, 1.9), (0.45, t, 3.2))]
    if item.startswith('QN01_Wall_Door'):
        return [((-1.0, -t, 0), (-0.5, t, 3.2)), ((0.5, -t, 0), (1.0, t, 3.2)), ((-0.5, -t, 2.1), (0.5, t, 3.2))]
    if item.startswith('QN01_Wall_Corner'):
        return [((-0.5, -0.5, 0), (0.5, -0.15, 3.2)), ((-0.5, -0.15, 0), (-0.15, 0.5, 3.2))]
    if item.startswith('QN01_Door'):   # frame + closed leaves: disable the leaves' part when the door is opened
        return [((-0.5, -0.09, 0), (-0.415, 0.09, 2.1)), ((0.415, -0.09, 0), (0.5, 0.09, 2.1)),
                ((-0.415, -0.09, 1.98), (0.415, 0.09, 2.1)), ((-0.415, 0.06, 0.11), (0.415, 0.12, 1.98))]
    return [(tuple(lo), tuple(hi))]   # floors, windows


def join(objs, name):
    objs = [o for o in objs if o.type == 'MESH']
    if not objs:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


def earth_atlas(parts):
    """One continuous square for the tread. Separate the skirt, bottom and
    scattered stones so bake margins can never spill across the walking plane."""
    for o in parts:
        me = o.data
        uv = me.uv_layers.active.data
        if 'Detail_' in o.name:
            for loop in uv:
                loop.uv = (.82 + loop.uv.x*.17, .82 + loop.uv.y*.17)
            continue
        for e in me.edges:
            a,b = (me.vertices[i].co for i in e.vertices)
            if (abs(abs(a.x)-1.)<1e-5 and a.x==b.x or abs(abs(a.y)-1.)<1e-5 and a.y==b.y):
                e.use_edge_sharp = True
        for face in me.polygons:
            n = face.normal
            for i in face.loop_indices:
                x,y,z = me.vertices[me.loops[i].vertex_index].co
                if n.z > .9:
                    xy = (.405+.39*x, .405+.39*y)
                elif n.z < -.9:
                    xy = (.906+.079*x, .115-.079*y)
                else:
                    side = 0 if n.x>.9 else 1 if n.x<-.9 else 2 if n.y>.9 else 3
                    along = (y,-y,-x,x)[side]
                    xy = (.405+.255*along, .814+.044*side+.165*z)
                uv[i].uv = xy
        me.update()


def run(item):
    qb.reset_scene()
    main, det, meta = qb.build_module_to_scene(item)
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type != 'MESH']:
        bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    zmin = min(v.co.z for o in meshes for v in o.data.vertices)   # the hewn timbers' wobble can dip a hair below 0
    if abs(zmin) > 1e-6:
        for o in meshes:
            o.data.transform(Matrix.Translation((0, 0, -zmin)))
    detail = [o for o in meshes if 'Detail_' in o.name]
    body = [o for o in meshes if o not in detail]

    is_door = item.startswith('QN01_Door')
    parts = []
    if is_door:
        frame_parts = [o for o in body if '_Leaf' not in o.name]
        groups = {t: [o for o in body if f'_Leaf{t}_' in o.name] for t in ('L', 'R')}   # before any join removes objects
        for tag in ('L', 'R'):
            leaf = join(groups[tag], f'{item}_Leaf{tag}_LOD0')
            h = Vector(meta['hinges'][tag]) - Vector((0, 0, zmin))
            leaf.data.transform(Matrix.Translation(-h))
            leaf.location = h
            parts.append(leaf)
        body = frame_parts
    frame = join(body, f'{item}_LOD0')
    parts.insert(0, frame)
    det_o = join(detail, f'{item}_Detail_{"Hardware" if is_door else "Pebbles" if "Earth" in item else "Parts"}_LOD0')
    lod0 = parts + ([det_o] if det_o else [])
    bpy.context.view_layer.update()

    pts = [o.matrix_world @ Vector(c) for o in lod0 for c in o.bound_box]
    bounds = ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)])

    size = 1024 if item.startswith('QN01_Window') else 2048
    ensure_uv_non_overlapping(lod0, angle_deg=66.0, island_margin=0.003)
    if item == 'QN01_Floor_PackedEarth':
        earth_atlas(lod0)
    tex = bake_pbr_atlas(lod0, TEX / item, prefix=item, size=size, samples=16, ao_samples=32, margin=6)
    mat = make_baked_pbr_material(f'M_{item}', tex)
    for o in lod0:
        o.data.materials.clear()
        o.data.materials.append(mat)

    root = bpy.data.objects.new(item, None)
    bpy.context.scene.collection.objects.link(root)
    l1, l2, d1d2 = [], [], []
    for o in lod0:
        base = o.name[:-5]
        a = make_decimated_lod(o, f'{base}_LOD1', 0.50)
        b = make_decimated_lod(o, f'{base}_LOD2', 0.15)
        for x in (a, b):
            x.location = o.location
        (d1d2 if o is det_o else l1).append(a)
        (d1d2 if o is det_o else l2).append(b)
    col = None
    if not item.startswith('QN01_Roof'):
        col = boxes_mesh(f'{item}_Collision', collision_boxes(item, bounds))
    for o in lod0 + l1 + l2 + d1d2 + ([col] if col else []):
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_world = mw

    render_quick_view([o for o in lod0], PREV / f'{item}_postbake.png', az_deg=-30, el_deg=14, dist_mult=1.35, lens=45, res=(960, 720))

    kind = item.split('_')[1]
    info = export_asset_bundle(
        asset_id=item, name_zh=NAME_ZH[item], root_obj=root,
        lod0_objs=parts, lod1_objs=l1, lod2_objs=l2, detail_objs=([det_o] if det_o else []) + d1d2, col_obj=col,
        tex_paths=tex, tex_size=size, min_tier='standard',
        origin_desc={'Door': 'bottom centre of the 1.0 x 2.1 m opening at floor level; front -Y',
                     'Window': 'bottom centre of the 0.9 x 0.9 m opening (the sill); mount at z = 1.0 m in a window wall; front -Y',
                     'Roof': 'room centre on the wall top; mount at z = 3.2 m; ridge purlin underside at 1.4 (4.6 m in the room)',
                     'Floor': 'bottom centre of the 2 x 2 m slab; its top is z = 0.15 (floor 0.15 m above the street)',
                     'Wall': 'bottom centre of the segment; front -Y; ends cut flat on the grid (1 m segments, 0.5 m half segments)'}[kind],
        note=meta.get('desc', ''), reference=f'art/references/QN01/prompt.txt ({REF[kind]})',
        export_dir=EXPORT / item)
    p = EXPORT / item / 'model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    for k in ('mountOffsetZ',):
        if k in meta:
            mi[k] = meta[k]
    if is_door:
        mi['leaves'] = {f'{item}_Leaf{t}': {'hinge_m': [round(v, 4) for v in parts[i + 1].location], 'opens': 'inward, about +Z toward +Y, up to 100°'}
                        for i, t in enumerate(('L', 'R'))}
        mi['collision_note'] = 'the last box is the closed leaves; turn it off while the door is open'
    if item.startswith('QN01_Wall_Corner'):
        mi['origin_x_centre_m'] = round((bounds[0][0] + bounds[1][0]) / 2, 4)
        mi['origin_note'] = 'origin on the 1 x 1 m L grid (outer corner at -0.5, -0.5); the rubble plinth sticks out on the outer faces only'
    if item.startswith('QN01_Roof'):
        mi['collision'] = False
        mi['collision_note'] = 'overhead, never in the way'
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('QN01_EXPORT', item, json.dumps(info['lod_totals']), info['dimensions_m'])


if __name__ == '__main__':
    ids = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(qb.ALL_ITEMS)
    for it in ids:
        run(it)
