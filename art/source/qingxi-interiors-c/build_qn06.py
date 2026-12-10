"""QN06 半塌的空屋（H13 巷6，外 7 × 6 m，室內 6.3 × 5.3 m）的新構件。殼的牆、地、門窗用 QN01 套件拼
（build_qn06_layout.py）。對照 art/references/QN06/ruined-scene-cand-2.png、props-three-view-cand-1.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn06.py -- <item> ...   (存 blend/QN06_<item>.blend)
  build(<item>) 在目前場景建好，回傳 (root, main_objs, detail_objs, meta)。

  RoofBroken     屋架（照 QN01 的 7 × 6 m 做法）塌了背面右角：破洞裡的椽子斷掉、剩上半截的斷口劈裂，
                 後坡桁條斷在破洞邊，瓦底挖出不規則的洞，洞邊掛著幾片瓦。原點在牆頂的房間中心（裝在 z = 3.2）。  [Shell]
  FallenRafters  從破洞掉下來的兩根斷椽（一根斜靠後牆、一根躺在瓦堆上）和一段斷桁條，椽上還黏著瓦。     [Debris_Ruined]
  TileHeap       破洞底下的一堆碎瓦和灰土，整瓦、半瓦、碎片陷在土裡，幾片落葉。                       [Debris_Ruined]
  FloorLitter    滿地的落葉、碎瓦片：破洞下面和門口最多、靠牆一圈積著，屋中間少。                       [Debris_Ruined]
  Weeds_A        牆腳一溜矮草（貼牆）。                                                                [Debris_Ruined]
  Weeds_B        破洞下面一叢高草和闊葉雜草。                                                          [Debris_Ruined]
  Cobweb_A       牆角的蜘蛛網（兩面牆之間）。                                                          [Debris_Ruined]
  Cobweb_B       垂在樑下的一片舊網和掛著灰的絲。                                                      [Debris_Ruined]
  Stool          舊木凳（高 0.45 m），一腳裂開；打掃過的版本扶正用這件。                                [Debris_Cleaned]
  Stool_Toppled  同一張凳子翻倒側躺（荒廢版用這件）。                                                  [Debris_Ruined]

QN06 / QN07 共用：殼（牆、地、門窗、RoofBroken），只換地上的東西和破洞上的蓋子（QN07 的件在 build_qn07.py）。
放在室內的件，原點是它在房間裡的擺放點（PIVOT，地面 z = 0）；layout 照 PIVOT 擺回去。
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_furn as F                  # noqa: E402
import qn_ruin as Q                  # noqa: E402
import build_qn03b as qb             # noqa: E402
import build_qn01_openings as op     # noqa: E402

BLEND_DIR = HERE / 'blend'

# where each loose piece stands in the room (x, y; z = 0 on the floor unless given) -- the layout puts them here
PIVOT = {
    'FallenRafters': (2.30, 1.85, 0.0),
    'TileHeap': (2.25, 1.75, 0.0),
    'FloorLitter': (0.0, 0.0, 0.0),
    'Weeds_A': (-2.30, 2.50, 0.0),
    'Weeds_B': (2.85, 1.05, 0.0),
    'Cobweb_A': (-3.15, 2.65, 2.45),
    'Cobweb_B': (-1.05, 1.85, 2.78),
}

# the roof (QN01 build_roof with ext_w = 7): numbers it uses, for rebuilding the back slope round the hole
W_EXT, D_EXT, WALL_T = 7.0, 6.0, 0.35
YW = D_EXT / 2 - WALL_T / 2            # 2.825 wall centre line (front/back)
XG = W_EXT / 2 - WALL_T / 2            # 3.325 gable wall centre line
R_TIE, R_PUR, R_RIDGE = 0.12, 0.085, 0.095
Z_PUR = 2 * R_TIE + R_PUR
Z_RIDGE = 1.40 + R_RIDGE
RISE = (Z_RIDGE - Z_PUR) / YW
ANG = math.atan(RISE)
Y_OUT, Y_IN = YW + 0.45, 0.04
Y_Q = YW / 2
MOUNT_Z = 3.2


def rafter_z(y):
    """Centre height of a back-slope rafter at plan distance y from the ridge (roof coordinates, z = 0 at the tie-beam bottoms)."""
    return Z_RIDGE + R_RIDGE + 0.022 - RISE * y


def _shift(objs, px, py, pz=0.0, floor=True):
    """Move the pieces from room coordinates to the piece's own (origin at the pivot); with floor, drop the lowest point to z = 0."""
    bpy.context.view_layer.update()
    lo = min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices) if floor else pz
    for o in objs:
        o.location = (o.location.x - px, o.location.y - py, o.location.z - lo)
    return lo


def _rescan(objs, wood_name):
    """The kit's procedural wood and tile underside swapped for the scans: Wood060 (old dark roof timber, along each
    piece's long axis) and RoofingTiles001; the gable plaster is already the kit's plaster scan."""
    wood, tile = qb.teahouse_wood(wood_name, stain=(0.36, 0.31, 0.26)), None
    for k, o in enumerate(objs):
        if o.type != 'MESH' or not o.data.materials:
            continue
        n = o.data.materials[0].name
        if n.startswith('QN01_Wood'):
            Q.scan_wood(o, wood, seed=k)
        elif n.startswith('QN01_TileUnder'):
            tile = tile or Q.tile_scan_mat(wood_name.replace('Wood', 'Tiles'))
            o.data.materials.clear(); o.data.materials.append(tile)


# ------------------------------------------------------------------ the shell: the broken roof
def _holed_tile_slab(name, half_x, mat, step=0.24):
    """The back slope's tile underside (QN01 _tile_slab, s = +1) with the hole cut out: every grid cell in the hole is
    dropped, and the edges between kept and dropped cells are closed, so the slab stays a closed solid."""
    nx, ny = int(2 * half_x / (step / 4)), 24
    z_top = Z_RIDGE + R_RIDGE + 0.055
    xs = [-half_x + 2 * half_x * i / nx for i in range(nx + 1)]
    ys = [Y_OUT * j / ny for j in range(ny + 1)]
    keep = [[not Q.in_hole((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) for i in range(nx)] for j in range(ny)]
    bm = bmesh.new()
    V = {}

    def v(layer, i, j):
        k = (layer, i, j)
        if k not in V:
            x, y = xs[i], ys[j]
            wave = 0.012 * (0.5 - 0.5 * math.cos(math.tau * x / step)) if layer == 0 else 0.0
            V[k] = bm.verts.new((x, y, z_top - RISE * y + wave + (0.035 if layer else 0.0)))
        return V[k]
    for j in range(ny):
        for i in range(nx):
            if not keep[j][i]:
                continue
            bm.faces.new((v(0, i, j), v(0, i + 1, j), v(0, i + 1, j + 1), v(0, i, j + 1)))
            bm.faces.new((v(1, i, j + 1), v(1, i + 1, j + 1), v(1, i + 1, j), v(1, i, j)))
            for (di, dj, a, b) in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)),
                                   (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                ii, jj = i + di, j + dj
                if 0 <= ii < nx and 0 <= jj < ny and keep[jj][ii]:
                    continue
                bm.faces.new((v(0, *a), v(0, *b), v(1, *b), v(1, *a)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    edge = [((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) for j in range(ny) for i in range(nx)
            if keep[j][i] and any(0 <= i + di < nx and 0 <= j + dj < ny and not keep[j + dj][i + di]
                                  for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    return op.ct.mesh_obj(bm, name, mat, False), edge


def build_roof_broken():
    root = F.make_empty('QN06_RoofBroken_Root')
    main, det = op.build_roof('QN06_Roof', ext_w=W_EXT, ext_d=D_EXT, wall_t=WALL_T)
    M = op.mats()
    by_name = {o.name: o for o in main}
    keep = []
    rng = random.Random(61)
    broken_ends = []
    n_r = int((2 * XG) / 0.24)
    for k in range(n_r + 1):   # back-slope rafters through the hole: keep the stretches outside it
        nm = f'QN06_Roof_RafterB{k}'
        o = by_name[nm]
        x = -XG + 2 * XG * k / n_r
        ys = [Y_IN + (Y_OUT - Y_IN) * t / 160 for t in range(161)]
        inside = [Q.in_hole(x, y) for y in ys]
        if not any(inside):
            continue
        bpy.data.objects.remove(o, do_unlink=True)
        main.remove(o)
        runs, start = [], None
        for y, h in zip(ys, inside):
            if not h and start is None:
                start = y
            if h and start is not None:
                runs.append((start, y)); start = None
        if start is not None:
            runs.append((start, ys[-1]))
        for r_i, (y0, y1) in enumerate(runs):
            if y1 - y0 < 0.12:
                continue
            y1b = y1 - (0.0 if y1 >= Y_OUT - 1e-6 else rng.uniform(0.0, 0.05))
            yc = (y0 + y1b) / 2
            Ls = (y1b - y0) / math.cos(ANG)
            seg = op.box(f'QN06_Roof_RafterB{k}_{r_i}', (x, yc, rafter_z(yc)), (0.045, Ls, 0.06), M['wy'], wob=0.25)
            seg.rotation_euler = (-ANG, 0.0, 0.0)
            main.append(seg)
            down = Vector((0, math.cos(ANG), -math.sin(ANG)))
            up = Vector((0, math.sin(ANG), math.cos(ANG)))
            if y1 < Y_OUT - 1e-6:   # broken lower end (toward the hole)
                broken_ends.append((Vector((x, y1b, rafter_z(y1b))), down, up))
            if y0 > Y_IN + 1e-6:    # broken upper end of a stretch below the hole
                broken_ends.append((Vector((x, y0, rafter_z(y0))), -down, up))
    for e_i, (p, ax, up) in enumerate(broken_ends):
        main += Q.splinters(root, M['wy'], p, ax, Vector((1, 0, 0)), up, n=3, length=(0.04, 0.13), size=(0.012, 0.016),
                            seed=700 + e_i, name=f'QN06_Roof_Splinter{e_i}')
    # the back purlin breaks at the hole's edge; the rest of it is down on the floor (FallenRafters)
    pb = by_name['QN06_Roof_PurlinB']
    bpy.data.objects.remove(pb, do_unlink=True); main.remove(pb)
    xb = next(x / 100 for x in range(-330, 330) if Q.in_hole(x / 100, Y_Q))
    z_q = Z_PUR + (Z_RIDGE - Z_PUR) * (1 - Y_Q / YW)
    main.append(op.log('QN06_Roof_PurlinB', (-XG, Y_Q, z_q), (xb - 0.02, Y_Q, z_q), R_PUR, M['wx']))
    main += Q.splinters(root, M['wx'], Vector((xb - 0.03, Y_Q, z_q)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)),
                        n=4, length=(0.06, 0.18), size=(0.03, 0.028), seed=760, name='QN06_Roof_PurlinSplinter')
    # tile underside: rebuild the back slope with the hole cut out, a few tiles left hanging off its edge
    tb = by_name['QN06_Roof_TilesB']
    bpy.data.objects.remove(tb, do_unlink=True); main.remove(tb)
    slab, edge = _holed_tile_slab('QN06_Roof_TilesB', XG + 0.02, M['tile'])
    main.append(slab)
    rng.shuffle(edge)
    specs = []
    for (x, y) in edge[:9]:
        z = Z_RIDGE + R_RIDGE + 0.055 - RISE * y + 0.0175 + 0.006 * (0.5 - 0.5 * math.cos(math.tau * x / 0.24))   # mid-slab: the tile still holds on
        hang = rng.uniform(0.6, 1.15)   # tipped down off the edge into the hole
        out = math.atan2(y - Q.HOLE_C[1], x - Q.HOLE_C[0]) + math.pi   # pointing into the hole
        M_ = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(out, 4, 'Z') @ Matrix.Rotation(hang, 4, 'Y')
              @ Matrix.Translation((0.05, 0, 0)))
        specs.append((M_, dict(L_=0.22, R=0.075, arc=2.0, jag=rng.choice((0.0, 0.3, 0.6)))))
    main.append(Q.tiles_object('QN06_Roof_HangingTiles', None, Q.tile_scan_mat(), specs, seed=71))
    _rescan(main + det, 'M_QN06_RoofWood')
    for o in main + det:
        o.parent = root
    _shift(main + det, 0.0, 0.0)   # the logs' wobble dips 2 mm below the tie-beam line: rest the lowest point on the wall top
    meta = {'atlas': 2048, 'name_zh': '塌了一角的屋架和瓦底（7 × 6 m）', 'size': '7.0 x 6.0 m house, mount z = 3.2, ridge underside 4.6 m',
            'mountOffsetZ': MOUNT_Z,
            'origin': 'room centre on the wall top (mount at z = 3.2); tie-beam bottoms at z = 0, ridge purlin underside at z = 1.4',
            'note': '照 QN01 的屋架（兩榀屋架、脊桁、前後桁、牆上桁、0.24 m 一根的椽、瓦底、山牆）做 7 × 6 m；背面右角塌了：'
                    '破洞裡的椽子斷在洞邊、斷口劈裂，後坡桁條斷在 x = %.2f m，瓦底挖出不規則的洞、洞邊掛著九片瓦。'
                    '破洞的中心約在房間 (2.4, 2.1)，從洞看得到天；Light_Hole 放在洞口。' % xb}
    return root, main, det, meta


# ------------------------------------------------------------------ what came down
def build_fallen_rafters():
    root = F.make_empty('QN06_FallenRafters_Root')
    M = op.mats()
    parts = []
    rng = random.Random(81)
    down = Vector((0, 0, -1))
    # A: leans from the heap up against the back wall's top edge, one end splintered, two tiles still on it
    fa, ta = Vector((1.35, 1.594, 0.21)), Vector((3.10, 1.62, 3.17))   # its foot on the fallen purlin, its top against the right wall's top edge
    for nm, (p0, p1, sec) in {'RafterA': (fa, ta, (0.045, 0.06)), 'RafterB': (Vector((1.48, 0.95, 0.035)), Vector((2.88, 1.88, 0.19)), (0.045, 0.06))}.items():
        ax = (p1 - p0).normalized()
        o = op.box(f'Fallen_{nm}', (p0 + p1) / 2, (sec[0], (p1 - p0).length, sec[1]), M['wy'], wob=0.3)
        o.rotation_euler = Vector((0, 1, 0)).rotation_difference(ax).to_euler()
        parts.append(o)
        side = ax.cross(Vector((0, 0, 1))).normalized()
        upv = side.cross(ax).normalized()
        for end, d in ((p0, -ax), (p1, ax)):
            parts += Q.splinters(root, M['wy'], end, d, side, upv, n=3, length=(0.05, 0.15), size=(0.012, 0.016),
                                 seed=800 + len(parts), name=f'Fallen_{nm}_Splinter{len(parts)}')
    # two tiles nailed-on/mortared to rafter A near its top, and one on B
    axA = (ta - fa).normalized()
    sideA = axA.cross(Vector((0, 0, 1))).normalized()
    upA = sideA.cross(axA).normalized()
    specs = []
    for t, (dz, jag) in ((0.78, (0.0, 0.0)), (0.86, (0.0, 0.5))):
        c = fa + (ta - fa) * t + upA * 0.035
        R_ = Matrix((sideA, axA, upA)).transposed().to_4x4()
        specs.append((Matrix.Translation(c) @ R_ @ Matrix.Rotation(math.pi / 2, 4, 'Z'), dict(L_=0.22, R=0.075, jag=jag)))
    parts.append(Q.tiles_object('Fallen_Tiles', None, Q.tile_scan_mat(), specs, seed=82))
    # the broken purlin end on the floor beside the heap, splintered where it snapped
    p0, p1 = Vector((0.98, 1.78, 0.085)), Vector((2.22, 1.16, 0.13))   # across rafter B
    parts.append(op.log('Fallen_Purlin', p0, p1, 0.085, M['wx']))
    ax = (p1 - p0).normalized()
    parts += Q.splinters(root, M['wx'], p1, ax, ax.cross(Vector((0, 0, 1))).normalized(), Vector((0, 0, 1)), n=4,
                         length=(0.07, 0.2), size=(0.03, 0.026), seed=880, name='Fallen_PurlinSplinter')
    _rescan(parts, 'M_QN06_FallenWood')
    for o in parts:
        o.parent = root
    px, py, _ = PIVOT['FallenRafters']
    _shift(parts, px, py)
    meta = {'atlas': 2048, 'name_zh': '掉下來的斷椽和斷桁條', 'size': 'about 1.6 x 1.7 m, 3.1 m tall (the leaning rafter)',
            'origin_axis': f'origin at the room point ({px}, {py}) on the floor, not the box centre: put it there',
            'collision': True,
            'note': '從破洞掉下來的：一根斷椽從瓦堆斜靠到後牆頂、上段還黏兩片瓦，一根短斷椽橫在瓦堆和地上，'
                    '一段斷桁條躺在瓦堆旁；斷口都劈裂。只在荒廢版（QN06）。'}
    return root, parts, [], meta


def build_tile_heap():
    root = F.make_empty('QN06_TileHeap_Root')
    M = op.mats()
    cx, cy, _ = PIVOT['TileHeap']
    dirt, hgt = Q.mound('Heap_Dirt', root, Q.earth_mat(), cx, cy, 0.95, 0.80, 0.20, seed=91)
    parts = [dirt]
    rng = random.Random(92)
    specs = []
    placed = []
    for k in range(150):   # tiles and shards half buried in the heap, more and bigger near the top, smaller toward the edge
        for _try in range(40):   # each its own spot: two tiles lying one in the other would share a face plane
            a = rng.uniform(0, math.tau)
            d = 0.80 * rng.random() ** 0.8   # well inside the heap's wobbly outline
            x, y = cx + 0.95 * d * math.cos(a), cy + 0.80 * d * math.sin(a)
            if all((x - px) ** 2 + (y - py) ** 2 > 0.085 ** 2 for px, py in placed):
                break
        else:
            continue
        placed.append((x, y))
        z = hgt(x, y)
        n = Q.heap_normal(hgt, x, y)
        whole = rng.random() < 0.40 * (1 - d) + 0.08
        kw = dict(L_=0.22 if whole else rng.uniform(0.07, 0.15), R=0.075, arc=rng.uniform(1.2, 2.0) if not whole else 2.0,
                  jag=0.0 if whole else rng.uniform(0.3, 0.8), cut=0.0 if whole else rng.choice((0.0, 0.4)))
        flip = rng.random() < 0.45   # lying either way up
        sink = rng.uniform(0.006, 0.02) + 0.015 * d   # bitten into the dirt: the flatter edge needs more
        M_ = Q.frame_on(x, y, z - sink, n, rng.uniform(0, math.tau), tilt=(rng.uniform(-0.45, 0.45) + (math.pi if flip else 0.0), rng.uniform(-0.3, 0.3)))
        specs.append((M_, kw))
    parts.append(Q.tiles_object('Heap_Tiles', None, Q.tile_scan_mat(), specs, seed=93))
    for k in range(14):   # lumps of the plaster and adobe that came down with it
        a = rng.uniform(0, math.tau); d = rng.uniform(0.1, 0.85)
        x, y = cx + 0.95 * d * math.cos(a), cy + 0.80 * d * math.sin(a)
        s = rng.uniform(0.035, 0.08)
        o = op.ct.rock(f'Heap_Lump_{k}', (s * 1.3, s, s * 0.7), Q.earth_mat(f'M_QN06_Lump_{k}'), seed=950 + k, round_=0.4, cuts=6, crack=0.5, sub=2)
        o.location = (x, y, hgt(x, y) + s * 0.12)
        o.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, math.tau))
        parts.append(o)
    buf = op.ct.LeafBuf()
    pts = []
    for k in range(26):
        a = rng.uniform(0, math.tau); d = rng.uniform(0.2, 0.85)
        x, y = cx + 0.95 * d * math.cos(a), cy + 0.80 * d * math.sin(a)
        pts.append((x, y, hgt(x, y), Q.heap_normal(hgt, x, y)))
    Q.leaves(buf, rng, pts, lift=-0.002)   # pressed into the dirt
    lv = buf.build('Heap_Leaves', Q.dry_leaf_mat())
    parts.append(lv)
    for o in parts:
        o.parent = root
    _shift(parts, cx, cy)
    meta = {'double_sided': True, 'name_zh': '破洞底下的碎瓦堆', 'size': 'about 2.0 x 1.7 m, 0.3 m high',
            'origin_axis': f'origin at the heap centre ({cx}, {cy}) on the floor', 'collision': False,
            'collision_note': 'low (0.3 m): walked over, no box',
            'note': '一圈灰土（混白灰泥碎屑）堆起約 0.2 m，上面半埋著一百五十片整瓦、半瓦和碎片（有正有反），'
                    '十四塊掉下來的灰泥土坯塊，二十幾片落葉。只在荒廢版（QN06）。'}
    return root, parts, [], meta


def _density(x, y):
    """How many leaves end up where: most under the hole and at the door, a drift along the walls, few in the middle."""
    hole = math.exp(-(((x - 2.3) / 1.4) ** 2 + ((y - 1.8) / 1.2) ** 2))
    door = math.exp(-((x / 0.9) ** 2 + ((y + 2.6) / 0.8) ** 2))
    wall = math.exp(-min(Q.IN_X - abs(x), Q.IN_Y - abs(y)) / 0.25)
    return 0.12 + 0.9 * hole + 0.7 * door + 0.6 * wall


def build_floor_litter():
    root = F.make_empty('QN06_FloorLitter_Root')
    M = op.mats()
    rng = random.Random(101)
    pts, shards = [], []
    while len(pts) < 420:
        x, y = rng.uniform(-Q.IN_X + 0.05, Q.IN_X - 0.05), rng.uniform(-Q.IN_Y + 0.05, Q.IN_Y - 0.05)
        if 1.3 < x < 3.2 and 0.9 < y < 2.7 and ((x - 2.25) / 0.95) ** 2 + ((y - 1.75) / 0.8) ** 2 < 1.0:
            continue   # the heap has its own
        if rng.random() < _density(x, y) / 1.7:
            pts.append((x, y, 0.0, (0, 0, 1)))
    # settled dust over most of the floor (thicker by the walls and under the hole, thin and broken in the middle);
    # every leaf and shard lies in it, so none is a loose island
    def keep(x, y):
        return True
    dust, zt = Q.film('Litter_Dust', root, Q.earth_mat('M_QN06_SettledDust'), -Q.IN_X + 0.02, Q.IN_X - 0.02, -Q.IN_Y + 0.02, Q.IN_Y - 0.02,
                      keep, seed=103)
    pts = [(x, y, zt(x, y) - 0.0025, n) for (x, y, z, n) in pts if keep(x, y)]
    buf = op.ct.LeafBuf()
    Q.leaves(buf, rng, pts, lift=0.0, pitch=0.22)
    parts = [dust, buf.build('Litter_Leaves', Q.dry_leaf_mat())]
    while len(shards) < 46:   # shards thrown out from the heap and a few kicked toward the door
        a = rng.uniform(0, math.tau); d = rng.uniform(1.0, 2.4) ** 1.0
        x, y = 2.25 + 1.0 * d * math.cos(a), 1.75 + 0.85 * d * math.sin(a)
        if abs(x) > Q.IN_X - 0.08 or abs(y) > Q.IN_Y - 0.08 or not keep(x, y):
            continue
        kw = dict(L_=rng.uniform(0.05, 0.13), R=0.075, arc=rng.uniform(0.9, 1.6), jag=rng.uniform(0.3, 0.8))
        flip = rng.random() < 0.5
        h_arc = kw['R'] * (1 - math.cos(kw['arc'] / 2))   # how far the long edges stand below the crest when it lies hollow side down
        tx, ty = rng.choice((-1, 1)) * rng.uniform(0.12, 0.25), rng.choice((-1, 1)) * rng.uniform(0.08, 0.2)   # kicked over: tipped, never flat in the dust
        M_ = Q.frame_on(x, y, zt(x, y) - 0.0015 + (0.011 if not flip else h_arc), (0, 0, 1), rng.uniform(0, math.tau),
                        tilt=((math.pi if flip else 0.0) + tx, ty))
        shards.append((M_, kw))
    parts.append(Q.tiles_object('Litter_Shards', None, Q.tile_scan_mat(), shards, seed=102))
    for o in parts:
        o.parent = root
    _shift(parts, 0.0, 0.0)
    meta = {'atlas': 2048, 'name_zh': '滿地落葉和碎瓦片', 'size': 'the whole floor, 6.3 x 5.3 m',
            'origin_axis': 'origin at the room centre on the floor', 'collision': False, 'collision_note': 'flat litter, no box',
            'double_sided': True,
            'note': '一層積灰鋪滿地（3 mm 上下、底面離地 2 mm），四百片上下的乾落葉（褐到土黃，捲、對折）'
                    '和四十六片碎瓦壓在灰裡：破洞底下和門口最多，靠牆一圈積著，屋中間少；葉子是單面，材質要雙面（Render Face Both）。只在荒廢版（QN06）。'}
    return root, parts, [], meta


def _weeds(name, clumps, seed, broad=0):
    root = F.make_empty(f'QN06_{name}_Root')
    rng = random.Random(seed)
    xs_ = [c[0] for c in clumps]; ys_ = [c[1] for c in clumps]
    soil, _h = Q.mound(f'{name}_Soil', root, Q.earth_mat(f'M_QN06_{name}_Soil'), (min(xs_) + max(xs_)) / 2, (min(ys_) + max(ys_)) / 2,
                       (max(xs_) - min(xs_)) / 2 + 0.16, (max(ys_) - min(ys_)) / 2 + 0.14, 0.035, seed=seed, rings=5, seg=20, rough=0.006)
    buf = op.ct.LeafBuf()
    for (x, y, h, n, spread) in clumps:
        op.ct.grass(buf, (x, y, 0.0), rng, h=h, n=n, spread=spread, dry=0.22, w=0.007)
    for k in range(broad):   # broad-leaved weeds: a short stem with a rosette of oval leaves
        x, y = rng.uniform(-0.18, 0.18), rng.uniform(-0.15, 0.15)
        for j in range(rng.randint(5, 8)):
            a = rng.uniform(0, math.tau)
            out = Vector((math.cos(a), math.sin(a), 0))
            d = (out * rng.uniform(0.5, 1.0) + Vector((0, 0, rng.uniform(0.3, 1.0)))).normalized()
            side = d.cross(Vector((0, 0, 1))).normalized()
            upv = side.cross(d).normalized()
            g = rng.uniform(0.85, 1.25)
            buf.leaf(Vector((x, y, rng.uniform(0.0, 0.015))), d, side, upv, rng.uniform(0.09, 0.17), 0.045, op.ct.OVAL,
                     fold=0.25, curl=0.1, droop=rng.uniform(0.1, 0.35), tint=(0.8 * g, 0.85 * g, 0.7 * g), tip=(1.1 * g, 1.05 * g, 0.8 * g),
                     nu=5, nv=2, twist=rng.uniform(-0.3, 0.3))
    o = Q.weld(buf.build(f'{name}_Blades', Q.weed_mat()))
    o.parent = root
    _shift([o, soil], 0.0, 0.0)   # blade roots dip a hair below the floor: set the lowest point on it
    return root, [soil, o]


def build_weeds_a():
    root, parts = _weeds('Weeds_A', [(-0.30, 0.02, 0.26, 22, 0.06), (0.0, 0.05, 0.34, 30, 0.07), (0.28, 0.03, 0.22, 18, 0.05),
                                     (0.52, 0.05, 0.16, 12, 0.04)], seed=111)
    meta = {'name_zh': '牆腳一溜矮草', 'size': 'about 0.9 x 0.3 m, 0.35 m tall', 'collision': False, 'double_sided': True,
            'origin_axis': 'origin on the floor at the clump line; its +Y side goes against the wall',
            'collision_note': 'grass, no box',
            'note': '四叢高矮不一的禾草貼著牆腳，混兩成枯黃的葉；單面葉片，材質要雙面。只在荒廢版（QN06）。'}
    return root, parts, [], meta


def build_weeds_b():
    root, parts = _weeds('Weeds_B', [(0.0, 0.0, 0.55, 40, 0.10), (-0.22, 0.15, 0.38, 26, 0.08), (0.2, -0.12, 0.30, 20, 0.06)],
                         seed=121, broad=3)
    meta = {'name_zh': '破洞底下的一叢雜草', 'size': 'about 0.8 x 0.7 m, 0.6 m tall', 'collision': False, 'double_sided': True,
            'origin_axis': 'origin at the clump centre on the floor', 'collision_note': 'grass, no box',
            'note': '破洞下面照得到雨和光的地方長出來的：一大叢高禾草（0.55 m）、兩叢矮的，加三株闊葉雜草；材質要雙面。只在荒廢版（QN06）。'}
    return root, parts, [], meta


def build_cobweb_a():
    """A corner web: walls on the local planes y = 0 (along +X) and x = 0 (along +Y), the room in the +X +Y quadrant;
    turn it -90 degrees to sit in the back-left corner."""
    root = F.make_empty('QN06_Cobweb_A_Root')
    rng = random.Random(131)
    bm = bmesh.new()
    H = 0.70
    hub = Vector((0.16, 0.16, 0.42))
    anchors = []
    for k in range(5):   # on wall 1 (y = 0)
        anchors.append(Vector((rng.uniform(0.15, 0.62), 0.0, rng.uniform(0.05, H))))
    for k in range(5):   # on wall 2 (x = 0)
        anchors.append(Vector((0.0, rng.uniform(0.15, 0.62), rng.uniform(0.05, H))))
    anchors += [Vector((0.0, 0.0, H)), Vector((0.0, 0.0, 0.08))]   # up and down the corner line
    anchors.sort(key=lambda p: math.atan2(p.z - hub.z, (p.x - p.y)))
    SHEET = Vector((1, 1, 0))   # the web is a sheet across the corner
    bk = bmesh.new()
    g = bmesh.ops.create_icosphere(bk, subdivisions=1, radius=0.012)   # the knot of silk at the hub: the body; the threads are Detail_
    bmesh.ops.transform(bk, matrix=Matrix.Translation(hub) @ Matrix.Diagonal((1.0, 1.0, 0.7, 1.0)), verts=g['verts'])
    radials, used = [], []
    for a in anchors:
        d = (a - hub).normalized()
        if any(d.angle(u) < math.radians(15) for u in used):   # two radials nearly together would lie along each other
            continue
        used.append(d)
        rl = Q.sag_line(hub + d * 0.009, a, 0.012, n=12)
        radials.append(rl)
        Q.thread(bm, rl, ref=SHEET)

    def on_radial(rl, f):
        k = min(11, int(f * 12)); t = f * 12 - k
        return rl[k].lerp(rl[k + 1], t)
    for ring in range(1, 7):   # the catching spiral: sagging threads from radial to radial
        f = ring / 7.5
        pts = [on_radial(rl, f) + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.0006 for rl in radials]
        path = [pts[0]]   # one continuous thread round the ring (no joints where two pieces would overlap)
        for i in range(len(pts) - 1):
            path += Q.sag_line(pts[i], pts[i + 1], 0.008 + 0.01 * f, n=4)[1:]
        Q.thread(bm, path, r=0.0009, ref=SHEET)
    for k in range(5):   # dust-heavy strands hanging out of it
        p = on_radial(rng.choice(radials), rng.uniform(0.3, 0.9)) + SHEET.normalized() * rng.choice((-1, 1)) * 0.0033   # tied on beside a radial
        Q.thread(bm, [p, p + Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), -rng.uniform(0.08, 0.25)))], r=0.0013, ref=SHEET)
    wm = Q.web_mat()
    o = Q.mesh_from(bm, 'Detail_Silk', root, wm, smooth=False)
    knot = Q.mesh_from(bk, 'Knot', root, wm, smooth=True)
    _shift([o, knot], 0.0, 0.0)
    meta = {'detail_tag': 'Silk', 'name_zh': '牆角的蜘蛛網', 'size': 'about 0.65 x 0.65 m, 0.7 m tall', 'collision': False,
            'origin_axis': 'origin at the foot of the corner line (the two walls meet along local z); turn -90 deg for the back-left corner',
            'collision_note': 'cobweb, no box',
            'note': '兩面牆之間的舊網：十二根放射絲從中心拉到兩面牆和牆角線，六圈下垂的橫絲，五條掛著灰的垂絲；'
                    '絲做成 2 mm 的細三角管（不用透明貼圖）。只在荒廢版（QN06）。'}
    return root, [knot], [o], meta


def build_cobweb_b():
    """A web hanging under a beam: anchored along the local X line at the top, sagging loops and dust strands."""
    root = F.make_empty('QN06_Cobweb_B_Root')
    rng = random.Random(141)
    bm = bmesh.new()
    top = 0.42
    xs = [-0.36 + 0.09 * k + rng.uniform(-0.025, 0.025) for k in range(9)]   # anchor points at least 4 cm apart
    Y = Vector((0, 1, 0))   # the web hangs in the XZ plane
    bt = bmesh.new()
    Q.thread(bt, [Vector((-0.40, 0.0, top + 0.0012)), Vector((0.40, 0.0, top + 0.0012))], r=0.0016, ref=Y)   # the silk along the beam (the body)
    loops = []
    for i in range(len(xs)):   # loops between points on the top silk, hanging down
        for j in range(i + 1, min(i + 4, len(xs))):
            p0, p1 = Vector((xs[i] + 0.004 * (j - i), 0.0, top)), Vector((xs[j] - 0.004 * (j - i), 0.0, top))
            pts = Q.sag_line(p0, p1, rng.uniform(0.06, 0.22), n=8)
            Q.thread(bm, pts, r=0.0010, ref=Y)
            loops.append(pts)
    for k in range(10):   # cross threads from loop to loop, tied on just in front of / behind them (1.3 mm clear: touching, not lying along)
        la, lb = rng.sample(loops, 2)
        sy = rng.choice((-1, 1)) * 0.0031
        a = la[rng.randint(2, 6)] + Vector((0.0, sy, 0.0)); b = lb[rng.randint(2, 6)] + Vector((0.0, sy, 0.0))
        if (a - b).length > 0.03:
            Q.thread(bm, Q.sag_line(a, b, 0.015, n=4), r=0.0008, ref=Y)
    for k, lp in enumerate(rng.sample(loops, 7)):   # dusty strands hanging off the bottoms of seven different loops
        p = lp[4] + Vector((0.0, (-1) ** k * 0.0034, 0.0))
        q = p + Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.02, 0.02), -rng.uniform(0.10, 0.30)))
        Q.thread(bm, Q.sag_line(p, q, 0.0, n=3), r=0.0014, ref=Y)
    wm = Q.web_mat()
    o = Q.mesh_from(bm, 'Detail_Silk', root, wm, smooth=False)
    silk = Q.mesh_from(bt, 'TopSilk', root, wm, smooth=False)
    _shift([o, silk], 0.0, 0.0)
    meta = {'detail_tag': 'Silk', 'name_zh': '垂在樑下的舊網', 'size': 'about 0.8 m long, 0.45 m deep', 'collision': False,
            'origin_axis': 'origin under the middle of the web at its lowest point; its top (z = 0.45) goes against the beam underside',
            'collision_note': 'cobweb, no box',
            'note': '從樑底一串點垂下來的網：一圈圈下垂的絲兜、十條橫絲連成一片、七條掛灰的垂絲。只在荒廢版（QN06）。'}
    return root, [silk], [o], meta


# ------------------------------------------------------------------ the stool
def _stool():
    root, parts, m, tops, bots = qb.bench('QN06_Stool', Ls=0.50, Ws=0.22, Ts=0.058, H=0.45, leg_in=0.15, splay=(0.05, 0.035),
                                         sec=(0.045, 0.040), rails=((0.21, 0.12),), round_r=0.012, stain=(0.46, 0.45, 0.42), seed=150)
    # the cracked leg: a long sliver splitting off its lower half, and a shallow chip out of the seat edge
    t, b = tops[(1, -1)], bots[(1, -1)]
    ax = (t - b).normalized()
    p0 = b + ax * 0.04
    p1 = b + ax * 0.24
    sl = F.hewn_timber(root, 'Leg_Sliver', (0, 0, 0), (0.012, 0.010, (p1 - p0).length), m, grain_axis='Z', bevel=0.002,
                       wobble=0.0006, seed=155)
    R = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized()).to_matrix().to_4x4()
    sl.data.transform(Matrix.Translation((p0 + p1) / 2 + Vector((0.020, -0.020, 0))) @ R @ Matrix.Rotation(0.06, 4, 'X'))
    parts.append(sl)
    return root, parts, m


def build_stool():
    root, parts, m = _stool()
    meta = {'name_zh': '舊木凳（扶正）', 'size': '0.50 x 0.22 m seat, 0.45 m high', 'collision': True,
            'note': '灰白風化的舊木：厚座板、四支外撇方腳、前後兩根長橫棖（0.21 m）和兩端兩根短橫棖（0.12 m）；右前腳下半截裂出一條木片。'
                    '打掃過的版本（QN07）扶正靠牆擺；荒廢版用翻倒的 Stool_Toppled。'}
    return root, parts, [], meta


def build_stool_toppled():
    root, parts, m = _stool()
    bpy.context.view_layer.update()
    # roll it onto its long side (about X) until the seat edge and the two feet on that side all touch the ground
    best = None
    for k in range(60, 131):
        a = math.radians(k)
        R = Matrix.Rotation(a, 4, 'X')
        zs = [(R @ (o.matrix_world @ v.co)).z for o in parts for v in o.data.vertices]
        seat = [(R @ (parts[0].matrix_world @ v.co)).z for v in parts[0].data.vertices]
        feet = [(R @ (o.matrix_world @ v.co)).z for o in parts if o.name.startswith('Leg_') for v in o.data.vertices]
        lo = min(zs)
        gap = abs(min(seat) - lo) + abs(min(feet) - lo)
        if best is None or gap < best[0]:
            best = (gap, a)
    R = Matrix.Rotation(best[1], 4, 'X')
    for o in parts:
        o.data.transform(R @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.parent = root
    bpy.context.view_layer.update()
    pts = [(o.matrix_world @ v.co) for o in parts for v in o.data.vertices]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    lo = min(p.z for p in pts)
    for o in parts:
        o.data.transform(Matrix.Translation((-cx, -cy, -lo)))
    meta = {'name_zh': '翻倒的舊木凳', 'size': 'the stool on its side, about 0.6 x 0.5 x 0.3 m', 'collision': True,
            'note': '同一張凳子（Stool）往側面翻倒：座板一邊和那一側的兩隻腳著地（轉 %.0f 度）。只在荒廢版（QN06）。' % math.degrees(best[1])}
    return root, parts, [], meta


ITEMS = {'RoofBroken': build_roof_broken, 'FallenRafters': build_fallen_rafters, 'TileHeap': build_tile_heap,
         'FloorLitter': build_floor_litter, 'Weeds_A': build_weeds_a, 'Weeds_B': build_weeds_b,
         'Cobweb_A': build_cobweb_a, 'Cobweb_B': build_cobweb_b, 'Stool': build_stool, 'Stool_Toppled': build_stool_toppled}


def build(item):
    op._MATS.clear()   # the kit materials are cached per scene; a fresh scene needs fresh ones
    return ITEMS[item]()


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(ITEMS)
    for v in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, parts, det, meta = build(v)
        bpy.context.view_layer.update()
        objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        mn = [round(min(p[i] for p in pts), 4) for i in range(3)]
        mx = [round(max(p[i] for p in pts), 4) for i in range(3)]
        print('CHECK', v, 'min', mn, 'max', mx, 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))
        BLEND_DIR.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'QN06_{v}.blend'))
