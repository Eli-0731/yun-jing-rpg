"""QN03a / QN04a floor grit (r3, 12-16): the loose grit of a shop floor, laid where it collects in that room.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/qn_grit.py -- QN03a_TeaHouse [QN04a_PotteryShop]

Reads the room's <ID>_Layout.json (walls, door, furniture, walkways) and exports <room prefix>_FloorGrit next to it,
placed at the room origin. Every grain has a reason to be where it is:
  - wall feet: a drift that thins over the first 5-10 cm, patchy along the wall, heavier in the corners;
  - the door: a fan of grit carried in on shoes, mostly to the sides of the threshold (the middle is scuffed clear);
  - furniture: small clusters round table and bench feet, dust along shelf and vat bases, crumbs under the benches;
  - the stove (tea house): ash flakes and charcoal bits in front of the firing openings;
  - walkways: almost nothing - feet keep them clear.
Sizes: mostly 3-7 mm grit, a third 6-16 mm stones, a few 16-32 mm pebbles. Each grain is ray-cast onto the floor
modules' real surface and sunk a little, so none floats on the 5 mm relief. Not an object (no three-view): loose
material, like the floor module's own Detail_Pebbles.
"""
from pathlib import Path
import json
import math
import random
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import build_qn01_lib as lib   # noqa: E402
import qn_gpu   # noqa: E402,F401  (bake_pbr_atlas picks the GPU through build_qn02d_common)
from build_qn02d_common import (   # noqa: E402
    TOOLING_ROOT, REPO_ROOT, bake_pbr_atlas, make_baked_pbr_material, render_quick_view, export_asset_bundle,
)
import qn_room as R   # noqa: E402

ROOMS = {
    'QN03a_TeaHouse': dict(asset='QN03a_FloorGrit', pkg='QN03a', inner=(-4.15, -2.65, 4.15, 2.65), door=(-1.5, 1.5),
                           seed=303, count=4000, name_zh='茶屋地面砂土（牆腳、門口、桌凳腳、爐前灰）'),
    'QN04a_PotteryShop': dict(asset='QN04a_FloorGrit', pkg='QN04a', inner=(-3.65, -2.65, 3.65, 2.65), door=(-0.5, 0.5),
                              seed=404, count=3400, name_zh='陶器店地面砂土（牆腳、門口、架腳、缸底）'),
}
CELL = 0.01


def value_noise(rng, shape, k):
    h, w = shape
    a = rng.random((h // k + 2, w // k + 2))
    y, x = np.mgrid[0:h, 0:w]
    ix, iy, tx, ty = x // k, y // k, (x % k) / k, (y % k) / k
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    return (a[iy, ix] * (1 - tx) + a[iy, ix + 1] * tx) * (1 - ty) + (a[iy + 1, ix] * (1 - tx) + a[iy + 1, ix + 1] * tx) * ty


def rect_of(asset, x, y, rot):
    return R.footprint(asset, x, y, rot)


def weights(cfg, layout, rng):
    x0, y0, x1, y1 = cfg['inner']
    nx, ny = int(round((x1 - x0) / CELL)), int(round((y1 - y0) / CELL))
    X = x0 + (np.arange(nx) + .5) * CELL
    Y = y0 + (np.arange(ny) + .5) * CELL
    X, Y = np.meshgrid(X, Y)
    d0, d1 = cfg['door']
    in_door = (X > d0) & (X < d1)
    dfront = np.where(in_door, 9.0, Y - y0)
    dwall = np.minimum.reduce([X - x0, x1 - X, dfront, y1 - Y])
    along = value_noise(rng, X.shape, 23)                       # patchy along the wall: 0.2 m swells and gaps
    corner = np.exp(-np.minimum(X - x0, x1 - X) / .14) * np.exp(-np.minimum(Y - y0, y1 - Y) / .14)
    zone = np.zeros(X.shape, np.int8)                           # 0 base, 1 wall, 2 door, 3 furniture, 4 ash
    W = {}
    W[1] = np.exp(-dwall / .06) * (.15 + 1.35 * along ** 1.6) * (1 + 2.2 * corner)
    half = (d1 - d0) / 2
    cx = (d0 + d1) / 2
    lat = np.abs(X - cx) / half
    inward = Y - y0
    side = np.clip(.35 + .65 * lat ** 1.5, 0, 1) * np.clip((1.25 - lat) / .25, 0, 1)
    W[2] = np.where(inward > 0, np.exp(-inward / .42), 0) * side * 1.1 * (.5 + value_noise(rng, X.shape, 9))
    W[3] = np.zeros(X.shape)
    W[4] = np.zeros(X.shape)
    shell = ('QN01_', 'QN03a_PlankBay', 'QN04a_UpperFloor')
    for p in layout['pieces']:
        a = p['asset']
        if a.startswith(shell) or a.endswith('_FloorGrit') or p.get('dropped') or p['location_m'][2] > .5:
            continue
        x, y, _z = p['location_m']
        fx0, fy0, fx1, fy1 = rect_of(a, x, y, p['rotation_z_deg'])
        dx = np.maximum(np.maximum(fx0 - X, X - fx1), 0)
        dy = np.maximum(np.maximum(fy0 - Y, Y - fy1), 0)
        dout = np.hypot(dx, dy)
        inside = (dx == 0) & (dy == 0)
        if 'Bench' in a or 'Table' in a:
            legs = [(fx0 + .05, fy0 + .05), (fx1 - .05, fy0 + .05), (fx1 - .05, fy1 - .05), (fx0 + .05, fy1 - .05)]
            for lx, ly in legs:
                W[3] += .85 * np.exp(-np.hypot(X - lx, Y - ly) / .045)
            W[3] += np.where(inside, .10, 0)                    # crumbs and grit under the seat
        else:                                                    # shelves, vats, jars, stove, stair: dust along the base
            W[3] += .55 * np.where(inside, 0, np.exp(-dout / .035))
        if 'Stove' in a:
            # ash and charcoal in front of the two firing openings (the -Y face, as placed)
            for ox in (fx0 + .42 * (fx1 - fx0), fx0 + .78 * (fx1 - fx0)):
                r = np.hypot((X - ox) / 1.0, (Y - (fy0 - .02)) / .75)
                W[4] += np.where(Y < fy0, np.exp(-r / .16), 0)
    walk = np.zeros(X.shape, bool)
    for v in layout.get('walkways', {}).values():
        a0, b0, a1, b1 = v['rect_m']
        walk |= (X > a0) & (X < a1) & (Y > b0) & (Y < b1)
    # feathered over ~15 cm: a hard rectangle edge left a thin ridge of dust film along each walkway (r3 floor close-up)
    def blur(a, r):
        c = np.cumsum(np.cumsum(np.pad(a, ((r + 1, r), (r + 1, r)), mode='edge'), 0), 1)
        return (c[2 * r + 1:, 2 * r + 1:] - c[:-2 * r - 1, 2 * r + 1:] - c[2 * r + 1:, :-2 * r - 1] + c[:-2 * r - 1, :-2 * r - 1]) / (2 * r + 1) ** 2
    wf = blur(blur(walk.astype(float), 7), 7)
    clear = 1 - .88 * wf
    for k in (1, 3, 4):
        W[k] = W[k] * clear
    door_keep = np.clip((1.15 - inward) / .35, 0, 1)          # the door fan fades out over the first metre, no edge
    W[2] = W[2] * (door_keep + (1 - door_keep) * clear)
    W[0] = np.full(X.shape, .006) * (1 - .7 * wf)
    return X, Y, W


SIZES = {   # zone: [(probability, r_min, r_max, kind)]
    0: [(.55, .006, .012, 'stone'), (.45, .014, .026, 'stone')],
    1: [(.60, .0032, .007, 'grit'), (.32, .007, .016, 'stone'), (.08, .018, .032, 'stone')],
    2: [(.70, .003, .006, 'grit'), (.26, .006, .014, 'stone'), (.04, .015, .024, 'stone')],
    3: [(.75, .003, .006, 'grit'), (.25, .006, .012, 'stone')],
    4: [(.55, .003, .008, 'ash'), (.45, .004, .012, 'char')],
}


def floor_bvh(layout):
    d = R.files('QN01_Floor_PackedEarth')
    blend = next(d.glob('QN01_Floor_PackedEarth*.blend'))
    with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.endswith('_LOD0') and 'Detail' not in n]
    src_o = next(o for o in dst.objects if o is not None)
    verts, faces = [], []
    for p in layout['pieces']:
        if p['asset'] != 'QN01_Floor_PackedEarth':
            continue
        m = Matrix.Translation(Vector(p['location_m'])) @ Matrix.Rotation(math.radians(p['rotation_z_deg']), 4, 'Z')
        base = len(verts)
        verts += [m @ v.co for v in src_o.data.vertices]
        faces += [[base + i for i in poly.vertices] for poly in src_o.data.polygons]
    bpy.data.objects.remove(src_o, do_unlink=True)
    return BVHTree.FromPolygons(verts, faces)


def drift(bm, X, Y, W, tree, slot):
    """The dust film: a heightfield on a 2 cm grid wherever the wall, door, furniture and ash weights pile up.
    Up to 5 mm high; where it runs out its vertices sink 1.2 mm under the floor, so the edge melts into the earth."""
    m = W[1] + .9 * W[2] + .45 * W[3] + .8 * W[4]
    m = m[:m.shape[0] // 2 * 2, :m.shape[1] // 2 * 2]
    m = m.reshape(m.shape[0] // 2, 2, m.shape[1] // 2, 2).mean(axis=(1, 3))
    xs = X[:X.shape[0] // 2 * 2:2, :X.shape[1] // 2 * 2:2] + CELL / 2
    ys = Y[:Y.shape[0] // 2 * 2:2, :Y.shape[1] // 2 * 2:2] + CELL / 2
    c = np.cumsum(np.cumsum(np.pad(m, ((3, 2), (3, 2)), mode='edge'), 0), 1)
    m = (c[5:, 5:] - c[:-5, 5:] - c[5:, :-5] + c[:-5, :-5]) / 25.0
    h = np.clip((m - .30) * .0045, 0, .0045)
    ny, nx = h.shape
    on = h > 0
    cell = on[:-1, :-1] | on[1:, :-1] | on[:-1, 1:] | on[1:, 1:]
    need = np.zeros_like(on)
    need[:-1, :-1] |= cell; need[1:, :-1] |= cell; need[:-1, 1:] |= cell; need[1:, 1:] |= cell
    vid = {}
    for j, i in zip(*np.nonzero(need)):
        x, y = float(xs[j, i]), float(ys[j, i])
        hit, *_ = tree.ray_cast(Vector((x, y, .3)), Vector((0, 0, -1)))
        z = (hit.z if hit is not None else 0.0) + float(h[j, i]) - .0012
        vid[(j, i)] = bm.verts.new((x, y, z))
    n = 0
    for j, i in zip(*np.nonzero(cell)):
        f = bm.faces.new((vid[(j, i)], vid[(j, i + 1)], vid[(j + 1, i + 1)], vid[(j + 1, i)]))
        f.material_index = slot
        n += 1
    return len(vid), n


def grain(bm, kind, r, rr):
    """One grain: a squashed, jittered icosahedron (grit: an octahedron - 8 triangles is plenty at 2-5 mm)."""
    if kind == 'grit':
        vs = [bm.verts.new(c) for c in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            bm.faces.new((vs[a], vs[b], vs[4]))
            bm.faces.new((vs[b], vs[a], vs[5]))
    else:
        vs = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)['verts']
    sx, sy = r * rr.uniform(.85, 1.3), r * rr.uniform(.7, 1.0)
    sz = r * {'grit': rr.uniform(.55, .8), 'stone': rr.uniform(.45, .7), 'ash': rr.uniform(.18, .3),
              'char': rr.uniform(.5, .85)}[kind]
    for v in vs:
        j = 1 + rr.uniform(-.16, .16)
        v.co = Vector((v.co.x * sx * j, v.co.y * sy * j, v.co.z * sz * j))
    return vs, sz


def mats():
    out = {}
    # grit: crumbs of the same earth (Ground103), a shade apart grain to grain ('tv'); stones: dark grey-brown river
    # gravel. The QN01 rubble stone read as pale blue-white chips at this size.
    for key, name, base in (('grit', 'QN_SoilCrumb', (.088, .062, .040)), ('stone', 'QN_Gravel', (.072, .064, .054))):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
        rp = N.new('ShaderNodeValToRGB')
        rp.color_ramp.elements[0].color = tuple(c * .62 for c in base) + (1,)
        rp.color_ramp.elements[1].color = tuple(c * 1.35 for c in base) + (1,)
        L.new(at.outputs['Fac'], rp.inputs[0])
        photo = lib.photo_lum(N, L, 'Ground103', lib.box_vec(N, L, .5), .6, lo=.6, hi=1.5)
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        L.new(rp.outputs[0], mx.inputs['A']); L.new(photo, mx.inputs['B']); L.new(mx.outputs['Result'], B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = .93 if key == 'grit' else .82
        out[key] = m
    for name, base, rough in (('QN_Ash', (.30, .29, .27), .95), ('QN_Charcoal', (.018, .016, .014), .78)):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 3.0
        rp = N.new('ShaderNodeValToRGB')
        rp.color_ramp.elements[0].color = tuple(c * .7 for c in base) + (1,)
        rp.color_ramp.elements[1].color = tuple(min(1, c * 1.35) for c in base) + (1,)
        L.new(nz.outputs['Fac'], rp.inputs[0]); L.new(rp.outputs[0], B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = rough
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; bp.inputs['Distance'].default_value = .0008
        L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
        out['ash' if 'Ash' in name else 'char'] = m
    # fine dust and sand piled a few mm high: the earth's own Ground103 scan, a little paler and greyer than the
    # trodden floor, fully matte - it is what makes a wall-foot drift read from the doorway
    m = bpy.data.materials.get('QN_DustDrift') or bpy.data.materials.new('QN_DustDrift')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    uv = lib.box_vec(N, L, 2.)
    photo = lib.photo_lum(N, L, 'Ground103', uv, .45, lo=.6, hi=1.4)
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    mx.inputs['A'].default_value = (.108, .080, .056, 1)   # ~12 % paler and a little greyer than the trodden earth
    L.new(photo, mx.inputs['B']); L.new(mx.outputs['Result'], B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .97
    L.new(lib.ct.bump(N, L, lib.photo_map(N, L, 'Ground103', 'Displacement', uv), .5, .002), B.inputs['Normal'])
    out['dust'] = m
    return out


def build(room_id):
    cfg = ROOMS[room_id]
    asset = cfg['asset']
    out_dir = R.EXP / cfg['pkg'] / room_id
    layout = json.loads((out_dir / f'{room_id}_Layout.json').read_text(encoding='utf-8'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = np.random.default_rng(cfg['seed'])
    rr = random.Random(cfg['seed'])
    X, Y, W = weights(cfg, layout, rng)
    total = sum(W[k].sum() for k in W)
    picks = []
    for k, w in W.items():
        n = int(round(cfg['count'] * w.sum() / total))
        if n == 0:
            continue
        p = (w / w.sum()).ravel()
        idx = rng.choice(p.size, size=n, replace=True, p=p)
        for i in idx:
            picks.append((k, X.flat[i] + rng.uniform(-CELL / 2, CELL / 2), Y.flat[i] + rng.uniform(-CELL / 2, CELL / 2)))
    counts = {k: sum(1 for z, *_ in picks if z == k) for k in W}
    print('GRIT_COUNTS', room_id, counts)

    tree = floor_bvh(layout)
    M = mats()
    pieces = []
    for zone, x, y in picks:
        u = rr.random()
        acc = 0
        for prob, r0, r1, kind in SIZES[zone]:
            acc += prob
            if u <= acc:
                break
        r = math.exp(rr.uniform(math.log(r0), math.log(r1)))
        hit, *_ = tree.ray_cast(Vector((x, y, .3)), Vector((0, 0, -1)))
        if hit is None:
            continue
        pieces.append((kind, r, x, y, hit.z, rr.uniform(0, math.tau), rr.uniform(-.25, .25), rr.uniform(-.25, .25), rr.random(),
                       rr.randrange(1 << 30)))

    film = {}

    def mesh_for(sel, name, with_film=True):
        bm = bmesh.new()
        tv = []
        slots = {M['dust'].name: 0}
        if with_film:   # first, so LOD0 and LOD1 start with the same film (shared UVs); LOD2 drops it
            nv, nf = drift(bm, X, Y, W, tree, 0)
            film['faces'] = nf
            tv += [.5] * nv
        for kind, r, x, y, z, yaw, tx, ty, t, gs in sel:
            vs, sz = grain(bm, kind, r, random.Random(gs))     # its own seed: LOD1/2 repeat the same grains exactly
            rot = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(tx, 3, 'X') @ Matrix.Rotation(ty, 3, 'Y')
            sink = sz * (.35 if kind in ('grit', 'stone') else .55)   # centre below the surface: a third to half buried
            for v in vs:
                v.co = rot @ v.co + Vector((x, y, z - sink))
            mi = slots.setdefault(M[kind].name, len(slots))
            faces = {f for v in vs for f in v.link_faces}
            for f in faces:
                f.material_index = mi
            tv += [t] * len(vs)
        o = lib.make_mesh_obj(bm, name, None, smooth=False, tv_vals=tv)
        for mname in sorted(slots, key=slots.get):
            o.data.materials.append(bpy.data.materials[mname])
        return o

    pieces.sort(key=lambda p: -p[1])   # biggest first: the LODs keep the stones and drop the finest grit
    o0 = mesh_for(pieces, f'{asset}_LOD0')
    t0 = sum(len(p.vertices) - 2 for p in o0.data.polygons)   # triangles, as the export counts them
    return cfg, asset, out_dir, pieces, mesh_for, o0, t0, counts, film


def run(room_id):
    cfg, asset, out_dir, pieces, mesh_for, o0, t0, counts, film = build(room_id)
    scene = bpy.context.scene
    root = bpy.data.objects.new(asset, None)
    scene.collection.objects.link(root)

    def keep(frac, with_film=True):
        out, n = [], (2 * film['faces'] if with_film else 0)   # the grains fill what the film leaves of the budget
        for p in pieces:
            f = 8 if p[0] == 'grit' else 20
            if n + f > frac * t0:
                break
            out.append(p); n += f
        return out
    lod1 = mesh_for(keep(.5), f'{asset}_LOD1')
    lod2 = mesh_for(keep(.15, False), f'{asset}_LOD2', with_film=False)
    film_loops = 4 * film['faces']

    o0.data.uv_layers.new(name='BakeUV')
    bpy.ops.object.select_all(action='DESELECT')
    o0.select_set(True)
    bpy.context.view_layer.objects.active = o0
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.002, area_weight=0.0, correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='SCALED', margin=0.002)
    bpy.ops.object.mode_set(mode='OBJECT')
    tex = bake_pbr_atlas([o0], TOOLING_ROOT / f'bake-cache/qingxi-interiors-c/{cfg["pkg"]}/{asset}', prefix=asset,
                         size=2048, samples=16, ao_samples=32, margin=4)
    mat = make_baked_pbr_material(f'M_{asset}', tex)
    # the LODs are subsets of LOD0 in the same order, so they share its baked UVs grain for grain
    src = np.empty(len(o0.data.loops) * 2, np.float32)
    o0.data.uv_layers['BakeUV'].data.foreach_get('uv', src)
    for lo, start in ((lod1, 0), (lod2, film_loops)):   # LOD2 has no film: its grains start after the film's loops
        n = len(lo.data.loops)
        lo.data.uv_layers.new(name='BakeUV').data.foreach_set('uv', src[start * 2:(start + n) * 2].copy())
    for o in (o0, lod1, lod2):
        for l in [l for l in o.data.uv_layers if l.name != 'BakeUV']:
            o.data.uv_layers.remove(l)
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.parent = root
    prev = REPO_ROOT / 'art/previews/qingxi-interiors-c' / cfg['pkg']
    render_quick_view([o0], prev / f'{asset}_postbake.png', az_deg=-32, el_deg=48, dist_mult=1.1, lens=45, res=(1280, 800))
    info = export_asset_bundle(
        asset_id=asset, name_zh=cfg['name_zh'], root_obj=root, lod0_objs=[o0], lod1_objs=[lod1], lod2_objs=[lod2],
        detail_objs=[], col_obj=None, tex_paths=tex, tex_size=2048, min_tier='standard',
        origin_desc=f'the {room_id} room origin (floor centre, z = 0 on the floor surface); place at 0, 0, 0 with no turn',
        note=(f'{room_id} 地面上的散砂土，照這間房的牆、門、家具和走道放：牆腳一條往外變薄的砂土帶（牆角多），門口內側'
              f'一片帶進來的砂土（兩邊多、正中被踩開），桌凳腳和架腳邊小堆，' + ('爐口前的草木灰和炭渣，' if 'Tea' in room_id else '') +
              f'走道上幾乎沒有。顆粒多半 3–7 mm，約三分之一 6–16 mm 小石、幾顆 16–32 mm 卵石；每粒都落在地面模組的實際起伏上、半埋。'
              f'各區顆粒數 {counts}。'),
        reference=f'procedural from {room_id}_Layout.json (loose grit, not an object: no three-view)',
        export_dir=REPO_ROOT / 'art/exports/qingxi-interiors-c' / cfg['pkg'] / asset)
    mi_p = REPO_ROOT / 'art/exports/qingxi-interiors-c' / cfg['pkg'] / asset / 'model_info.json'
    mi = json.loads(mi_p.read_text(encoding='utf-8'))
    mi['floor_dressing'] = {'note': 'loose grit lying on the room floor: grains are sunk a third to half into the earth and the dust film '
                                    'runs out under it, so the lowest point is a few cm below z = 0 by design', 'z_min_m': -0.04, 'z_max_m': 0.06}
    mi_p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('GRIT_EXPORT', asset, json.dumps(info['lod_totals']), info['dimensions_m'])


if __name__ == '__main__':
    for rid in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(ROOMS)):
        run(rid)
