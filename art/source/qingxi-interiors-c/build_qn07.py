"""QN07 空屋「打掃過」的版本：跟 QN06 同一個殼（牆、地、門窗、塌角屋架 QN06_RoofBroken），只換地上的東西和破洞上的蓋子。
對照 art/references/QN07/cleaned-scene-cand-1.png、QN06/props-three-view-cand-1.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn07.py -- <item> ...   (存 blend/QN07_<item>.blend)

  TilePile   碎瓦掃到左後牆角堆成一堆，夾著掃攏的灰土和幾片乾葉。                         [Debris_Cleaned]
  Broom      竹掃帚（竹竿柄、細竹枝紮成的帚頭、兩道麻繩），斜靠後牆。                      [Debris_Cleaned]
  MatCover   破洞從室內用一大張草蓆蓋住：草蓆綁在三根橫竹竿上，貼著屋頂斜面撐起，
             兩根竹竿從地上斜撐；蓆邊和牆頂之間漏一點光。                                   [Debris_Cleaned]
  扶正的凳子用 QN06_Stool。原點是它在房間裡的擺放點（PIVOT，地面 z = 0）。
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
import build_qn06 as B6              # noqa: E402
import build_qn03c as qc             # noqa: E402
import build_qn03b as qb             # noqa: E402
import build_qn01_openings as op     # noqa: E402

BLEND_DIR = HERE / 'blend'
PIVOT = {
    'TilePile': (-2.72, 2.22, 0.0),
    'Broom': (-2.02, 2.30, 0.0),
    'MatCover': (2.10, 1.75, 0.0),
}


def build_tile_pile():
    root = F.make_empty('QN07_TilePile_Root')
    M = op.mats()
    cx, cy, _ = PIVOT['TilePile']
    dirt, hgt = Q.mound('Pile_Dirt', root, Q.earth_mat('M_QN07_SweptEarth'), cx, cy, 0.46, 0.40, 0.20, seed=211, rough=0.015)
    parts = [dirt]
    rng = random.Random(212)
    specs = []
    for k in range(60):   # swept into a cone: whole tiles thrown on top, shards all through it
        a = rng.uniform(0, math.tau)
        d = 0.9 * rng.random() ** 0.7
        x, y = cx + 0.46 * d * math.cos(a), cy + 0.40 * d * math.sin(a)
        z = hgt(x, y) + 0.02 * (1 - d) * (k / 60)   # the later ones sit a little higher: stacked
        n = Q.heap_normal(hgt, x, y)
        whole = rng.random() < 0.25
        kw = dict(L_=0.22 if whole else rng.uniform(0.07, 0.15), R=0.075, arc=2.0 if whole else rng.uniform(1.1, 1.9),
                  jag=0.0 if whole else rng.uniform(0.3, 0.8), cut=0.0 if whole else rng.choice((0.0, 0.4)))
        flip = rng.random() < 0.5
        M_ = Q.frame_on(x, y, z - rng.uniform(0.014, 0.034) - 0.02 * d, n, rng.uniform(0, math.tau),
                        tilt=(rng.uniform(-0.5, 0.5) + (math.pi if flip else 0.0), rng.uniform(-0.35, 0.35)))
        specs.append((M_, kw))
    parts.append(Q.tiles_object('Pile_Tiles', None, Q.tile_scan_mat('M_QN07_TileScan'), specs, seed=213))
    buf = op.ct.LeafBuf()
    pts = []
    for k in range(10):
        a = rng.uniform(0, math.tau); d = rng.uniform(0.4, 0.85)
        x, y = cx + 0.46 * d * math.cos(a), cy + 0.40 * d * math.sin(a)
        pts.append((x, y, hgt(x, y), Q.heap_normal(hgt, x, y)))
    Q.leaves(buf, rng, pts, lift=-0.002)
    parts.append(buf.build('Pile_Leaves', Q.dry_leaf_mat('M_QN07_DryLeaf')))
    for o in parts:
        o.parent = root
    B6._shift(parts, cx, cy)
    meta = {'name_zh': '掃到牆角的一堆碎瓦', 'size': 'about 1.0 x 0.9 m, 0.3 m high', 'collision': False,
            'origin_axis': f'origin at the pile centre ({cx}, {cy}) on the floor', 'collision_note': 'low pile in the corner, no box',
            'double_sided': True,
            'note': '荒廢版那堆碎瓦掃攏到左後牆角：一圈灰土堆高約 0.2 m，六十片整瓦和碎片疊在上面，夾著十片乾葉。只在打掃版（QN07）。'}
    return root, parts, [], meta


def build_broom():
    root = F.make_empty('QN07_Broom_Root')
    rng = random.Random(221)
    mb = qc.bamboo_mat('M_QN07_BroomBamboo')
    mtw = qc.bamboo_mat('M_QN07_BroomTwigs', dark=True)
    rope = qb.rope_mat('M_QN07_BroomCord')
    parts = []
    lean = math.radians(14.0)
    ax = Vector((0, math.sin(lean), math.cos(lean)))   # up and toward the wall (+Y)
    side = Vector((1, 0, 0))
    out = side.cross(ax).normalized() * -1             # the broom's face, toward the room
    L_h, L_b = 1.18, 0.42
    base = Vector((0, 0, 0.0))
    hb = base + ax * (L_b * 0.62)                       # handle foot buried in the head
    ht = hb + ax * L_h
    parts.append(qc.tube('Handle', [hb.lerp(ht, t / 6) for t in range(7)], [0.0145 - 0.002 * t / 6 for t in range(7)], mb, root, sides=10))
    # the head: a flat fanned bundle (its surface reads as packed twigs through the bamboo scan along it), loose twigs
    # rooted in it standing out at the edges and the worn tips
    bm = bmesh.new()
    nu, nv = 10, 8
    rows = []
    for i in range(nu + 1):
        t = i / nu
        c = hb + ax * (0.06 * (1 - t)) + (Vector((0, 0, 0)) - hb - ax * 0.06) * t   # from the binding down to the floor
        c.z = max(c.z, 0.0) if i == nu else c.z
        w = 0.022 + 0.15 * t ** 0.8
        th = 0.012 + 0.010 * t
        ring = []
        for j in range(nv):
            a = math.tau * j / nv
            ring.append(bm.verts.new(c + side * (math.cos(a) * w) + out * (math.sin(a) * th)
                                     + Vector((0, 0, -0.012 * t * abs(math.cos(a)) ** 3))))
        rows.append(ring)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((rows[i][j], rows[i][(j + 1) % nv], rows[i + 1][(j + 1) % nv], rows[i + 1][j]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    head = Q.mesh_from(bm, 'Head', root, mtw, smooth=True, grain='Z')
    parts.append(head)
    bm = bmesh.new()
    for k in range(22):
        s = (k / 21 - 0.5) * 2
        t0 = rng.uniform(0.35, 0.7)
        c0 = hb + ax * (0.06 * (1 - t0)) - (hb + ax * 0.06) * t0
        w0 = (0.022 + 0.15 * t0 ** 0.8) * s * 0.8
        p0 = c0 + side * w0 + out * rng.uniform(-0.004, 0.004)
        tip = Vector((s * rng.uniform(0.17, 0.21), rng.uniform(-0.03, 0.03), rng.uniform(0.0, 0.03))) + out * rng.uniform(-0.02, 0.02)
        mid = p0.lerp(tip, 0.5) + out * rng.uniform(-0.01, 0.01)
        Q.thread(bm, [p0, mid, tip], r=rng.uniform(0.0016, 0.0024), sides=4)
    parts.append(Q.mesh_from(bm, 'Twigs', root, mtw, smooth=False, grain='Z'))
    for k, f in enumerate((0.02, 0.10)):   # two cord bindings round the bundle
        c = hb + ax * f
        bmc = bmesh.new()
        ring = [c + (side * math.cos(math.tau * i / 16) * 0.038 + out * math.sin(math.tau * i / 16) * 0.020) for i in range(17)]
        Q.thread(bmc, ring, r=0.004, sides=6)
        parts.append(Q.mesh_from(bmc, f'Cord_{k}', root, rope, seed=230 + k))
    B6._shift(parts, 0.0, 0.0)
    meta = {'name_zh': '竹掃帚', 'size': 'about 0.4 m wide, 1.45 m tall leaning 14 degrees', 'collision': False,
            'origin_axis': 'origin where the broom head meets the floor; it leans toward +Y (put it with +Y to the wall)',
            'collision_note': 'thin, leaning on a wall: no box',
            'note': '竹竿柄（1.18 m）、細竹枝紮成的扁帚頭往下散開（掃得磨短的一頭貼地），二十二根散枝從帚頭兩邊和尖端支出來，'
                    '兩道麻繩綁住；斜 14 度靠在後牆。只在打掃版（QN07）。'}
    return root, parts, [], meta


def build_mat_cover():
    """The straw mat under the hole: a plane following the roof slope 0.20 m under the rafter bottoms (clear of the back
    purlin), tied to three bamboo poles that run along X, two bamboo props from the floor."""
    root = F.make_empty('QN07_MatCover_Root')
    rng = random.Random(241)
    m_mat = Q.wicker_mat('M_QN07_StrawMat', 'Wicker005', scale=(7.0, 6.0), hue=0.53, sat=0.95, val=1.3, binding=(0.16, 0.135, 0.105))
    mb = qc.bamboo_mat('M_QN07_PoleBamboo')
    rope = qb.rope_mat('M_QN07_MatCord')
    x0, x1, y0, y1 = 1.05, 3.12, 0.85, 2.62

    def z_mat(y):   # room z of the mat's top face
        return B6.MOUNT_Z + B6.rafter_z(y) - 0.032 - 0.20
    nu, nv, T = 36, 30, 0.008
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    grid = {}
    for layer in (0, 1):
        for i in range(nu + 1):
            for j in range(nv + 1):
                u, v = i / nu, j / nv
                x = x0 + (x1 - x0) * u + 0.025 * noise.noise(Vector((u * 5, v * 5, 1.1))) * (1 if j in (0, nv) else 0)
                y = y0 + (y1 - y0) * v + 0.025 * noise.noise(Vector((u * 5, v * 5, 2.3))) * (1 if i in (0, nu) else 0)
                sag = 0.035 * abs(math.sin(math.pi * 2 * v))   # it sags between the poles
                z = z_mat(y) - sag - (T if layer == 0 else 0.0) + 0.006 * noise.noise(Vector((x * 6, y * 6, 0.4)))
                grid[(layer, i, j)] = bm.verts.new((x, y, z))
    wear = {}

    def face(vs, uvs):
        f = bm.faces.new(vs)
        for lp, uv in zip(f.loops, uvs):
            lp[uvl].uv = uv
    for i in range(nu):
        for j in range(nv):
            uv = [(i / nu * 1.1, j / nv), ((i + 1) / nu * 1.1, j / nv), ((i + 1) / nu * 1.1, (j + 1) / nv), (i / nu * 1.1, (j + 1) / nv)]
            face([grid[(1, i, j)], grid[(1, i + 1, j)], grid[(1, i + 1, j + 1)], grid[(1, i, j + 1)]], uv)
            face([grid[(0, i, j + 1)], grid[(0, i + 1, j + 1)], grid[(0, i + 1, j)], grid[(0, i, j)]], uv[::-1])
    for i in range(nu):
        for j in (0, nv):
            face([grid[(0, i, j)], grid[(0, i + 1, j)], grid[(1, i + 1, j)], grid[(1, i, j)]], [(0, 0), (0.03, 0), (0.03, 0.01), (0, 0.01)])
    for j in range(nv):
        for i in (0, nu):
            face([grid[(0, i, j)], grid[(1, i, j)], grid[(1, i, j + 1)], grid[(0, i, j + 1)]], [(0, 0), (0.01, 0), (0.01, 0.03), (0, 0.03)])
    band = 0.035   # the hemp edge binding: the straw-mat material reads it from the 'wear' attribute
    mat_o = F.finalize_bmesh(bm, 'Mat', root, m_mat, keep_existing_uv=True, smooth=True, seed=242,
                             wear_fn=lambda co: 1.0 if (co.x < x0 + band or co.x > x1 - band or co.y < y0 + band or co.y > y1 - band) else 0.0)
    parts = [mat_o]
    # three poles along X under the mat (at the sag peaks: v = 0, 0.5, 1), lashed with cord
    for k, v in enumerate((0.02, 0.5, 0.98)):
        y = y0 + (y1 - y0) * v
        z = z_mat(y) - T - 0.016   # cut 4 mm into the mat's underside (a clean cut, not a tangent graze)
        pts = [Vector((x0 - 0.12 + (x1 - x0 + 0.20) * t / 8, y, z + 0.004 * math.sin(t))) for t in range(9)]
        nrm = Vector((0, -math.sin(B6.ANG), math.cos(B6.ANG)))   # the mat's normal: the pole's facets are set off it
        bmp = bmesh.new()
        Q.thread(bmp, pts, r=0.020, sides=8, ref=nrm)   # facets 22.5 degrees off the mat's normal
        parts.append(Q.mesh_from(bmp, f'Pole_{k}', root, mb, seed=245 + k, grain='X'))
        for c_i, t in enumerate((0.12, 0.5, 0.88)):
            cx = x0 + (x1 - x0) * t
            bmc = bmesh.new()
            ring = [Vector((cx + 0.006 * math.sin(math.tau * q / 14), y + math.cos(math.tau * q / 14) * 0.026,
                            z + 0.004 + math.sin(math.tau * q / 14) * 0.029)) for q in range(15)]
            Q.thread(bmc, ring, r=0.0035, sides=6)
            parts.append(Q.mesh_from(bmc, f'Lash_{k}_{c_i}', root, rope, seed=250 + 3 * k + c_i))
    # two props from the floor to the middle pole and the low pole
    for k, (fx, fy, t, v) in enumerate(((1.62, 1.05, 0.28, 0.5), (2.62, 1.60, 0.72, 0.98))):
        y = y0 + (y1 - y0) * v
        top = Vector((x0 + (x1 - x0) * t, y - 0.004, z_mat(y) - T - 0.016 - 0.012))   # its head under the pole, lashed to it
        foot = Vector((fx, fy, 0.0))
        parts.append(qc.tube(f'Prop_{k}', [foot.lerp(top, s / 10) for s in range(11)], [0.024 - 0.004 * s / 10 for s in range(11)],
                             mb, root, sides=10))
    B6._shift(parts, *PIVOT['MatCover'][:2])
    meta = {'atlas': 2048, 'name_zh': '蓋破洞的草蓆和竹撐', 'size': 'mat 2.1 x 1.9 m on the slope, props from the floor to 3.9 m',
            'collision': True, 'origin_axis': f"origin at the room point {PIVOT['MatCover'][:2]} on the floor (the props stand on it)",
            'note': '一大張草蓆順著屋頂斜面撐在破洞底下（離椽子底 0.2 m，避開後坡桁條），綁在三根橫竹竿上（每根三道麻繩），'
                    '兩根竹竿從地上斜撐；蓆邊和後牆頂之間留一道縫漏光。只在打掃版（QN07）。'}
    return root, parts, [], meta


ITEMS = {'TilePile': build_tile_pile, 'Broom': build_broom, 'MatCover': build_mat_cover}


def build(item):
    op._MATS.clear()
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
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'QN07_{v}.blend'))
