import json, os
# 12/14 新區域放進村子（使用者：「你画然后边建模吧」）：Z1 曬穀場 → 之後 Z2 農家後院、Z3 修渠工地、Z4 溪西菜梯田
#   blender -b village/A1_village_story.blend -P zones/village_zones.py -- [z1] [save] [render] [tag=xx] [only=Z1a,Z1b]
#   save → village/A1_village_zones.blend（不覆蓋 story 版）；render → zones/vz_<tag>_<shot>.png
import bpy, bmesh, sys, math, os
from mathutils import Vector, Matrix
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'; ZD = A1 + 'zones/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'x')
sc = bpy.context.scene
SKIP = ('REF_', 'Camera', 'Sun', 'PREVIEW_', 'cam')


def place(path, tag, loc, rz):
    with bpy.data.libraries.load(path, link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if not n.startswith(SKIP)]
    root = bpy.data.objects.new(tag, None); sc.collection.objects.link(root); n = 0
    for o in d_.objects:
        if o is None or o.type not in ('MESH', 'CURVE', 'EMPTY'): continue
        sc.collection.objects.link(o)
        if o.parent is None: o.parent = root
        n += 1
    root.location = loc; root.rotation_euler.z = rz
    print('PLACED', tag, n, flush=True); return root


def clear_rect(cx, cy, hw, hd, keep=('Ground', 'V_Ground2', 'Terrain', 'V_CreekBed', 'ZN', 'STORY_', 'H')):
    """長方形範圍裡的小東西（竹叢、草、落葉、石頭）整個拿掉；大地面網格只刪範圍內的點"""
    gone = []
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.name.startswith(keep): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        sx = max(v.x for v in bb) - min(v.x for v in bb); sy = max(v.y for v in bb) - min(v.y for v in bb)
        cx_ = sum(v.x for v in bb) / 8; cy_ = sum(v.y for v in bb) / 8
        if max(sx, sy) < 8 and abs(cx_ - cx) < hw and abs(cy_ - cy) < hd:
            gone.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    for nm0 in [o.name for o in bpy.data.objects if o.name.startswith('Bamboo_Clump') and '_Culms' in o.name]:      # 竹叢：葉子散很開，用竹竿的位置判斷，竿＋葉一起拿掉
        o = bpy.data.objects.get(nm0)
        if o:
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; cx_ = sum(v.x for v in bb) / 8; cy_ = sum(v.y for v in bb) / 8
            if abs(cx_ - cx) < hw + 1.5 and abs(cy_ - cy) < hd + 1.5:
                for nm2 in (o.name, o.name.replace('_Culms', '_Leaves')):
                    if bpy.data.objects.get(nm2): gone.append(nm2); bpy.data.objects.remove(bpy.data.objects[nm2], do_unlink=True)
    for nm in ('V_Ground2', 'V_GroundCover', 'V_Ground2_E', 'V_GroundCover_E', 'V_BedLeaf', 'V_BedP', 'V_BedW'):
        o = bpy.data.objects.get(nm)
        if not o: continue
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
        kill = [v for v in bm.verts if abs((M @ v.co).x - cx) < hw and abs((M @ v.co).y - cy) < hd]
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); gone.append(f'{nm}:{len(kill)}v')
    print('CLEARED', len(gone), gone[:40], flush=True)


SHOTS = {}
# ---------------- Z1 曬穀場（30, −89.5），長邊東西向 ----------------
if 'z1' in AV:
    if 'before' not in AV:
        clear_rect(30, -89.5, 10.0, 6.0)
        place(ZD + 'ZN01_ThreshingFloor_v011.blend', 'ZONE_Z1_ThreshingFloor', (30, -89.5, 0), 0)
SHOTS.update({'Z1a': ((25.5, -76.5, 1.7), (31, -89, .3), 24),        # 從民居巷尾走過來
              'Z1b': ((14, -108, 13), (30, -88, 0), 28),            # 西南高處
              'Z1c': ((45, -99, 2.2), (27, -87, .4), 24)})         # 東南角稻田邊看回來
# ---------------- Z2 農家後院（H11、H13 屋後）----------------
import random
_GBVH = {}
def ground_z(x, y):
    """只對 Ground 一個物件做 BVH（建一次重複用）。原本每次都對整村 2.6 萬個物件 ray_cast，
    而且場景一改就要重算 depsgraph，放竹籬時每段都重算一次，慢到一兩個小時"""
    g = bpy.data.objects.get('Ground')
    if g is None: return 0.0
    key = (g.name, len(g.data.vertices), tuple(round(c, 3) for c in g.matrix_world.translation))
    if _GBVH.get('key') != key:
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get(); ge = g.evaluated_get(dg); me = ge.to_mesh()
        M = g.matrix_world; vs = [M @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
        _GBVH['t'] = BVHTree.FromPolygons(vs, ps); _GBVH['key'] = key; ge.to_mesh_clear()
    hit = _GBVH['t'].ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else 0.0


def mat_yard(tint=(.95, .80, .62), wet_k=.55):
    """院子泥地：Poly Haven brown_mud_02（有腳印、翻起的土塊），偏乾、褪色；豬圈那角偏濕偏黑"""
    m = bpy.data.materials.new('ZN02_YardMud'); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 2.2,) * 3; L.new(tc.outputs['Object'], mp.inputs['Vector'])
    P = 'D:/chengtian/4-素材與快取/polyhaven-ground/brown_mud_02_'
    def tex(suf, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P + suf, check_existing=True); t.image.colorspace_settings.name = cs
        t.projection = 'BOX'; t.projection_blend = .3; L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    c = tex('diff_2k.png', 'sRGB'); rg = tex('rough_2k.png', 'Non-Color'); nm_ = tex('nor_gl_2k.png', 'Non-Color')
    wet = nt.nodes.new('ShaderNodeTexNoise'); wet.inputs['Scale'].default_value = .18; L.new(tc.outputs['Object'], wet.inputs['Vector'])
    wr = nt.nodes.new('ShaderNodeMapRange'); wr.inputs['From Min'].default_value = .52; wr.inputs['From Max'].default_value = .66; L.new(wet.outputs['Fac'], wr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; L.new(wr.outputs['Result'], mx.inputs['Factor'])
    ci = [i for i in mx.inputs if i.type == 'RGBA']; L.new(c.outputs['Color'], ci[0]); ci[1].default_value = (wet_k, wet_k * .91, wet_k * .82, 1)
    br = nt.nodes.new('ShaderNodeMix'); br.data_type = 'RGBA'; br.blend_type = 'MULTIPLY'; br.inputs['Factor'].default_value = 1.0
    c2 = [i for i in br.inputs if i.type == 'RGBA']; L.new(next(o for o in mx.outputs if o.type == 'RGBA'), c2[0]); c2[1].default_value = (*tint, 1)
    L.new(next(o for o in br.outputs if o.type == 'RGBA'), b.inputs['Base Color'])
    rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'SUBTRACT'; L.new(rg.outputs['Color'], rm.inputs[0]); L.new(wr.outputs['Result'], rm.inputs[1]); rm.use_clamp = True
    L.new(rm.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .8; L.new(nm_.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def inside(px, py, poly):
    c = False; n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1: c = not c
    return c


def yard_ground(name, poly, mat, step=.25):
    """多邊形範圍的泥地，貼著地形；邊緣用雜訊咬進去，不是直線"""
    from mathutils import noise
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]; x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    nx, ny = int((x1 - x0) / step), int((y1 - y0) / step); idx = {}; vs = []; fs = []
    def ok(x, y):
        j = .45 * noise.noise(Vector((x * .6, y * .6, 9)))
        return inside(x + j, y - j, poly)
    zc = {}
    for jy in range(ny + 1):
        for ix in range(nx + 1):
            x, y = x0 + ix * step, y0 + jy * step
            if ok(x, y): idx[(ix, jy)] = len(vs); vs.append((x, y, ground_z(x, y) + .02 + .01 * noise.noise(Vector((x * 2, y * 2, 4)))))
    for jy in range(ny):
        for ix in range(nx):
            q = [(ix, jy), (ix + 1, jy), (ix + 1, jy + 1), (ix, jy + 1)]
            if all(k in idx for k in q): fs.append(tuple(idx[k] for k in q))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); print('YARD', name, len(fs)); return o


FENCE = 'D:/chengtian/4-素材與快取/a1-scene/team-assets/QP04/'
_FC = {}
def fence_piece(fn):
    if fn not in _FC:
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=FENCE + fn + '.glb')
        new = [o for o in bpy.data.objects if o not in before]
        for o in new: o.hide_render = True; o.hide_viewport = True; o.location.z -= 500
        _FC[fn] = [o for o in new if o.type == 'MESH' and o.name.split('.')[0].endswith('_LOD0')]
    return _FC[fn]


def put(fn, x, y, rz, sx=1.0, tag='ZONE_Z2_Fence'):
    for src in fence_piece(fn):
        o = src.copy(); o.hide_render = False; o.hide_viewport = False; sc.collection.objects.link(o); o.parent = None
        o.matrix_world = Matrix.Translation((x, y, ground_z(x, y) - .03)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((sx, 1, 1, 1))
        o.name = tag + '_' + fn


def fence_line(pts, kind, gates=(), rr=None):
    """沿折線放竹籬：每段 2 m（整段平均拉伸）；轉角放 Corner（沒有就用直段接）；gates＝(段號, 位置 0–1) 放缺口"""
    st = [f'{kind}_Straight_{c}' for c in ('A', 'B', 'C') if os.path.exists(FENCE + f'{kind}_Straight_{c}.glb')]
    for k in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]; L_ = math.hypot(bx - ax, by - ay); n = max(1, round(L_ / 2)); sx = L_ / (2 * n); rz = math.atan2(by - ay, bx - ax)
        gs = [g[1] for g in gates if g[0] == k]
        for i in range(n):
            t = (i + .5) / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            if any(abs(t - g) < .5 / n for g in gs):
                gp = f'{kind}_Gap' if os.path.exists(FENCE + f'{kind}_Gap.glb') else None
                if gp: put(gp, x, y, rz, sx)
                continue
            put(rr.choice(st), x, y, rz, sx)
    for (x, y) in (pts[0], pts[-1]):
        e = f'{kind}_End'
        if os.path.exists(FENCE + e + '.glb'): put(e, x, y, math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))


if 'z2' in AV:
    from mathutils import Matrix
    YA = [(45.0, -44.5), (58.5, -44.5), (58.5, -57.4), (45.0, -57.4)]
    YB = [(47.4, -57.6), (61.5, -57.6), (61.5, -68.5), (47.4, -68.5)]
    rr = random.Random(1214)
    for o in list(bpy.data.objects):
        if o.name.startswith('Bamboo_Clump3_') and o.name.endswith('.023'): bpy.data.objects.remove(o, do_unlink=True)
    for poly in (YA, YB):
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        cx, cy, hw, hd = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
        for o in list(bpy.data.objects):          # 院子裡只清草叢，菜畦、稻草堆、房子都留
            if o.type == 'MESH' and o.name.startswith(('GREEN', 'V_Bamboo', 'V_Grove')):
                p_ = o.matrix_world.translation
                if abs(p_.x - cx) < hw and abs(p_.y - cy) < hd: bpy.data.objects.remove(o, do_unlink=True)
        for nm in ('V_Ground2', 'V_GroundCover'):
            g2 = bpy.data.objects.get(nm)
            if not g2: continue
            bm = bmesh.new(); bm.from_mesh(g2.data); M = g2.matrix_world
            kill = [v for v in bm.verts if inside((M @ v.co).x, (M @ v.co).y, [(px + (.0 if True else 0), py) for px, py in poly]) and abs((M @ v.co).x - cx) < hw - .6 and abs((M @ v.co).y - cy) < hd - .6]
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(g2.data); bm.free()
    MY = mat_yard()
    yard_ground('ZONE_Z2_YardA', YA, MY); yard_ground('ZONE_Z2_YardB', YB, MY)
    fence_line([(45.0, -46.3), (45.0, -44.5), (58.5, -44.5), (58.5, -57.4), (45.0, -57.4), (45.0, -54.3)], 'QP04a', gates=((1, .38),), rr=rr)
    fence_line([(58.5, -57.6), (61.5, -57.6), (61.5, -68.5), (47.4, -68.5), (47.4, -65.0)], 'QP04c', gates=((2, .62),), rr=rr)
    # Josh 院子生活包的落點（交件後換成模型）
    for nm, x, y in (('QY01_豬圈', 54.5, -47.5), ('QY02_雞鴨舍', 49, -46.3), ('QY08_土灶', 47.3, -52.5), ('QY10_醬缸台', 56.5, -51.5),
                     ('QY04_牛棚', 57.5, -61), ('QY03_蜂箱', 56, -66.8), ('QY09_小神龕', 49.4, -59)):
        e = bpy.data.objects.new('SLOT_' + nm, None); e.location = (x, y, ground_z(x, y)); e.empty_display_size = 1; sc.collection.objects.link(e)
SHOTS.update({'Z2a': ((50.5, -74, 2.2), (54, -58, 1.2), 24),          # 從南邊小路看 H13 院子
              'Z2b': ((68, -40, 14), (52, -56, 1), 28),              # 東北高處看兩個院子
              'Z2c': ((51, -40.5, 1.7), (52, -52, 1.2), 24)})         # 北邊籬笆外看 H11 院子
# ---------------- Z4 溪西菜園（−64, −49），楓樹 TR06 留著 ----------------
if 'z4' in AV:
    if 'before' not in AV:
        clear_rect(-64, -49, 11.5, 6.0, keep=('Ground', 'V_Ground2', 'Terrain', 'V_CreekBed', 'ZN', 'STORY_', 'H', 'TR06', 'ZONE_'))
        place(ZD + 'ZN04_VegGarden_v004.blend', 'ZONE_Z4_VegGarden', (-64, -49, 0), 0)
        # John 的落點：QW06 擋土石牆沿溪岸、QW02 踏腳石過溪
        for nm, x, y in (('QW06_擋土石牆_北', -47.5, -44), ('QW06_擋土石牆_南', -47, -53), ('QW02_踏腳石', -43.5, -55)):
            e = bpy.data.objects.new('SLOT_' + nm, None); e.location = (x, y, 0); e.empty_display_size = 1; sc.collection.objects.link(e)
SHOTS.update({'Z4a': ((-48.5, -45.5, 1.8), (-62, -50, .4), 24),        # 溪岸南邊往西北看
              'Z4b': ((-50, -30, 20), (-64, -49, 0), 30),            # 東南高處
              'Z4c': ((-69, -38.5, 1.7), (-66, -50, .5), 24)})       # 北邊 H19 那頭走過來
# ---------------- Z3 石堰（QS03，核心組）：換掉舊的 V_Weir ----------------
if 'z3' in AV and 'before' not in AV:
    for nm in ('V_Weir', 'V_WeirFoam'):
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    place(ZD + 'ZN03_Weir_v006.blend', 'ZONE_Z3_Weir', (-37.5, -62, 0), math.radians(-20))
    fo = bpy.data.objects.get('V_Foam')          # 舊堰下那排白浪是照舊堰擺的，堰附近的拿掉（新堰自己有白沫）
    if fo:
        ca, sa = math.cos(math.radians(20)), math.sin(math.radians(20))
        bm = bmesh.new(); bm.from_mesh(fo.data); M = fo.matrix_world; kill = []
        for v in bm.verts:
            w = M @ v.co; dx, dy = w.x + 37.5, w.y + 62; lx, ly = dx * ca - dy * sa, dx * sa + dy * ca
            if -9 < lx < 7.5 and -3.5 < ly < 1.2: kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(fo.data); bm.free(); print('FOAM CUT', len(kill), flush=True)
if 'z3g' in AV:          # 12/15 QR05 竹籠石：堰下游兩岸護岸，東岸一個正在編的
    for o in [o for o in bpy.data.objects if o.name.startswith('ZONE_Z3_QR05')]:
        for c in list(o.children_recursive): bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(o, do_unlink=True)
    with bpy.data.libraries.load(ZD + 'ZN05_Gabion_v003.blend', link=False) as (s_, d_): d_.objects = list(s_.objects)
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o)
    # 世界座標：石砌岸牆在 y≈-73 結束，再往下是土岸，竹籠石就是護這段土岸；長軸順著溪（南北）
    for nm, (x, y), rz, sink in (('QR05f_Stack3_Old', (-39.3, -80.6), 78, .3), ('QR05e_Cage_Old_L22', (-40.0, -84.4), 72, .25),
                                 ('QR05b_Cage_L22', (-30.6, -76.8), 97, .22), ('QR05d_Cage_HalfWoven', (-28.4, -79.6), 70, .0)):   # 半編的放在東岸草地上
        r = bpy.data.objects.get(nm)
        r.location = (x, y, ground_z(x, y) - sink); r.rotation_euler.z = math.radians(rz); r.name = 'ZONE_Z3_' + nm
    for o in [o for o in bpy.data.objects if o.name.startswith('QR05') and o.parent is None]:
        for c in list(o.children_recursive): bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(o, do_unlink=True)
    print('GABIONS PLACED', flush=True)
SHOTS.update({'Z3w': ((-41.5, -70.5, .9), (-37, -62, -.3), 28),         # 石堰下游往上看
              'Z3x': ((-30.5, -66.5, 3.2), (-38.5, -61.5, -.4), 26),
              'Z3g': ((-27.5, -86.5, 2.6), (-37, -78, -.4), 26)})   # 東岸斜看石堰和兩端
# ---------------- 12/16 Z3 修渠工地：煉丹房南邊那段水渠換成一節節石砌渠（QS04），沿路排出修渠的進度 ----------------
#   渠口（溪邊）修好 → 正在清 → 淤住 → 轉彎 → 被斷枝堵住 → 好的 → 官道石板橋 → 出水口接稻田
def _segd(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def _pd(px, py, P): return min(_segd(px, py, P[i], P[i + 1]) for i in range(len(P) - 1))
OLD_CH = [(-37, -64), (-30, -90), (-20, -102), (0, -104), (16, -106)]
def _trench(x, y):
    d = _pd(x, y, OLD_CH); t = max(0.0, min(1.0, (d - .6) / 1.0)); return .5 * (1 - t * t * (3 - 2 * t))
CH_RUN = [('QR09a_Patched', 'S'), ('QR03b_HalfCleared', 'S'), ('QR03a_Silted', 'S'), ('QS04c_Bend30_L', 'L'),
          ('QR03c_Blocked', 'S', 10), ('QS04a_Straight_A', 'S'), ('QS04b_Straight_B', 'S'), ('QS04a_Straight_A', 'S'), ('QS04b_Straight_B', 'S')]
def ch_layout():
    pos, h, out = Vector((-30.4, -89.4, 0)), math.radians(-50), []
    R_ = 4 / math.radians(30)
    for it in CH_RUN:
        if len(it) > 2: h += math.radians(it[2])          # 轉彎後再小扭一點，接到官道石板橋
        out.append((it[0], pos.copy(), h))
        if it[1] == 'S': pos = pos + Vector((4 * math.cos(h), 4 * math.sin(h), 0))
        else:
            lx, ly = R_ * math.sin(math.radians(30)), R_ * (1 - math.cos(math.radians(30)))
            pos = pos + Vector((lx * math.cos(h) - ly * math.sin(h), lx * math.sin(h) + ly * math.cos(h), 0)); h += math.radians(30)
    return out
if 'z3c' in AV:
    lay = ch_layout()
    pts = []                                               # 新渠中心線（取樣）
    for nm, p0, h in lay:
        for k in range(9):
            s_ = k / 8 * 4; pts.append((p0.x + s_ * math.cos(h), p0.y + s_ * math.sin(h)))   # 彎段用直線近似（誤差 <0.3 m）
    end = pts[-1]
    print('CH END', [round(v, 2) for v in end], round(math.degrees(lay[-1][2]), 1), flush=True)
    o = bpy.data.objects.get('Channel')
    if o: bpy.data.objects.remove(o, do_unlink=True)      # 舊的一條綠色水面
    for o in list(bpy.data.objects):                       # 渠範圍裡的小東西（草叢、石頭）拿掉
        if o.type != 'MESH' or o.name.startswith(('Ground', 'V_', 'Terrain', 'ZN', 'ZONE', 'STORY_', 'H', 'LT01')): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb)) < 4 and \
           _pd(sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, pts) < 1.4: bpy.data.objects.remove(o, do_unlink=True)
    for nm in ('V_Ground2', 'V_GroundCover', 'V_BedLeaf', 'V_BedP', 'V_BedW'):
        o = bpy.data.objects.get(nm)
        if not o: continue
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if _pd((M @ v.co).x, (M @ v.co).y, pts) < 1.15], context='VERTS')
        bm.to_mesh(o.data); bm.free()
    # 每節渠的高度：兩岸「沒挖舊溝前」的地面
    segz = []
    for nm, p0, h in lay:
        nx, ny = -math.sin(h), math.cos(h); zs = []
        for s_ in (.3, 2, 3.7):
            for sd in (-1.7, 1.7):
                x, y = p0.x + s_ * math.cos(h) + sd * nx, p0.y + s_ * math.sin(h) + sd * ny
                zs.append(ground_z(x, y) + _trench(x, y))
        segz.append(sum(zs) / len(zs) - .08)
    # 地面：渠底下挖低、渠外舊溝填平（先把附近切細）
    g = bpy.data.objects['Ground']; bm = bmesh.new(); bm.from_mesh(g.data); M = g.matrix_world; Mi = M.inverted()
    near = [f for f in bm.faces if _pd((M @ f.calc_center_median()).x, (M @ f.calc_center_median()).y, pts) < 3.5]
    bmesh.ops.subdivide_edges(bm, edges=list({e for f in near for e in f.edges}), cuts=8, use_grid_fill=True)
    def segz_at(x, y):
        best = min(range(len(lay)), key=lambda i: _pd(x, y, pts[i * 9:i * 9 + 9])); return segz[best]
    for v in bm.verts:
        w = M @ v.co; d = _pd(w.x, w.y, pts)
        if d < .78: w.z = min(w.z, segz_at(w.x, w.y) - .9)      # 只挖到石牆裡面，牆外不留斜坡
        elif d < 3.4 and w.x < .3:                          # 牆外：兩岸鋪平到渠頂高度，再慢慢接回原地面（舊溝填掉）
            t = max(0.0, min(1.0, (d - 2.0) / 1.4)); t = t * t * (3 - 2 * t)
            zb = segz_at(w.x, w.y) + .06
            if w.z < zb - .6: continue                      # 渠口那邊是往溪裡下去的坡，不要墊高
            w.z = zb * (1 - t) + w.z * t                    # 牆邊就是渠頂高度，往外慢慢接回原地面（不再另外加舊溝深度，會鼓起來）
        else: continue
        v.co = Mi @ w
    bm.to_mesh(g.data); bm.free(); _GBVH.clear()
    for nm in ('V_Ground2', 'V_GroundCover'):              # 地面改過高低的地方，草也跟著貼回地面（不然被埋掉，留下光禿的一條）
        o = bpy.data.objects.get(nm)
        if not o: continue
        M2 = o.matrix_world; Mi2 = M2.inverted(); n_ = 0
        for v in o.data.vertices:
            w = M2 @ v.co
            if _pd(w.x, w.y, pts) < 3.6: w.z = ground_z(w.x, w.y); v.co = Mi2 @ w; n_ += 1
        print('GRASS RESNAP', nm, n_, flush=True)
    # 放每一節（每次從檔裡只拿那一節）
    for i, (nm, p0, h) in enumerate(lay):
        tok = nm.split('_')[0]
        with bpy.data.libraries.load(ZD + 'ZN12_Channel_s002.blend', link=False) as (s_, d_):
            d_.objects = [n for n in s_.objects if n.split('_')[0] == tok]
        root = None
        for ob in d_.objects:
            if ob is None: continue
            sc.collection.objects.link(ob)
            if ob.parent is None: root = ob
        root.location = (p0.x, p0.y, segz[i]); root.rotation_euler.z = h; root.name = 'ZONE_Z3C_%02d_%s' % (i, nm)
    # 出水口：官道石板橋東邊，接到稻田
    with bpy.data.libraries.load(ZD + 'ZN12_Channel_s002.blend', link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if n.split('_')[0] == 'QS04e']
    for ob in d_.objects:
        sc.collection.objects.link(ob)
        if ob.parent is None: ob_root = ob
    h = math.radians(-7); x, y = 4.7, -104.6
    ob_root.location = (x, y, ground_z(x + 2, y + 1.7) + _trench(x + 2, y + 1.7) - .08); ob_root.rotation_euler.z = h; ob_root.name = 'ZONE_Z3C_Outlet'
    # 修渠的東西：竹樁護岸（溪岸、渠口兩邊）、從渠裡拖出來的倒木和斷枝
    lib = {}
    for fn in ('ZN08_StakeBank_v003.blend', 'ZN07_Driftwood_v012.blend'):
        with bpy.data.libraries.load(ZD + fn, link=False) as (s_, d_): d_.objects = list(s_.objects)
        for ob in d_.objects:
            if ob is None: continue
            sc.collection.objects.link(ob)
            if ob.parent is None: lib[ob.name] = ob
    def put_r(nm, x, y, rz, sink=0.0):
        r = lib.pop(nm); r.location = (x, y, ground_z(x, y) - sink); r.rotation_euler.z = math.radians(rz); r.name = 'ZONE_Z3C_' + nm
    a2 = lay[1]; nx, ny = -math.sin(a2[2]), math.cos(a2[2])
    put_r('QR06a_StakeBank_L30', -31.6, -84.6, -84, .05)
    put_r('QR06c_StakeBank_Old_L30', -32.3, -92.8, -72, .05)
    put_r('QR02a', a2[1].x + .2 * math.cos(a2[2]) + 2.3 * nx, a2[1].y + .2 * math.sin(a2[2]) + 2.3 * ny, math.degrees(a2[2]) + 8, .06)
    b1 = lay[4]; nx, ny = -math.sin(b1[2]), math.cos(b1[2])
    put_r('QR02d', b1[1].x + 1.5 * math.cos(b1[2]) + 1.9 * nx, b1[1].y + 1.5 * math.sin(b1[2]) + 1.9 * ny, math.degrees(b1[2]) - 25, .05)
    put_r('QR02c', b1[1].x + 2.8 * math.cos(b1[2]) - 1.8 * nx, b1[1].y + 2.8 * math.sin(b1[2]) - 1.8 * ny, math.degrees(b1[2]) + 40, .02)
    for r in list(lib.values()):
        for c in list(r.children_recursive): bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(r, do_unlink=True)
    print('CHANNEL PLACED', len(lay), [round(z, 2) for z in segz], flush=True)
SHOTS.update({'Z3c1': ((3.5, -109.5, 2.0), (-16, -100, -.2), 26),        # 從官道往西看水渠
              'Z3c2': ((-9, -86, 8.5), (-20, -99, -.6), 24),             # 高處斜看整段
              'Z3c3': ((-23.5, -96.5, 1.7), (-30.5, -88.5, -.5), 28)})   # 渠口往溪邊看
# ---------------- 12/15 村邊水塘（官道西側空地、接在灌溉渠旁）＋ 村口土地公小廟（官道西側、面向官道）----------------
def load_root(fn, root):
    with bpy.data.libraries.load(ZD + fn, link=False) as (s_, d_): d_.objects = list(s_.objects)
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o)
    return bpy.data.objects[root]
if 'pond' in AV:
    import bmesh
    PC, RX, RY = Vector((-20, -115.5, 0)), 4.6, 3.0
    def ell(x, y): return ((x - PC.x) / RX) ** 2 + ((y - PC.y) / RY) ** 2
    for o in list(bpy.data.objects):                     # 塘範圍內的小東西（草叢、石頭、竹）拿掉——照橢圓，不是長方形
        if o.type != 'MESH' or o.name.startswith(('Ground', 'V_', 'Terrain', 'ZN', 'ZONE', 'STORY_', 'H')): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb)) < 8 and ell(sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8) < 1.25 ** 2:
            bpy.data.objects.remove(o, do_unlink=True)
    for nm in ('V_Ground2', 'V_GroundCover', 'V_BedLeaf', 'V_BedP', 'V_BedW'):
        o = bpy.data.objects.get(nm)
        if not o: continue
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if ell((M @ v.co).x, (M @ v.co).y) < (1.12 if nm == 'V_Ground2' else 1.2) ** 2], context='VERTS')
        bm.to_mesh(o.data); bm.free()
    r = load_root('ZN13_Pond_v003.blend', 'ZN13_Pond'); r.name = 'ZONE_POND'
    z0 = ground_z(PC.x, PC.y); r.location = (PC.x, PC.y, z0)
    bank = next(o for o in r.children if o.name.startswith('ZN13_PondBank'))
    bm = bmesh.new(); bm.from_mesh(bank.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.x / RX) ** 2 + (v.co.y / RY) ** 2 > 1.3 ** 2], context='VERTS')
    for v in bm.verts:                                   # 岸外的那圈貼著村子的地形，不是一塊平板
        e = (v.co.x / RX) ** 2 + (v.co.y / RY) ** 2
        if e > 1.0:
            w = r.matrix_world @ v.co; gz = ground_z(w.x, w.y) - z0 + .012
            k = min(1, (math.sqrt(e) - 1) / .15); v.co.z = v.co.z * (1 - k) + gz * k
    bm.to_mesh(bank.data); bm.free()
    g = bpy.data.objects['Ground']; bm = bmesh.new(); bm.from_mesh(g.data); M = g.matrix_world
    near = [f for f in bm.faces if ell((M @ f.calc_center_median()).x, (M @ f.calc_center_median()).y) < 1.9 ** 2]
    eds = list({e for f in near for e in f.edges})
    bmesh.ops.subdivide_edges(bm, edges=eds, cuts=8, use_grid_fill=True)     # 洞口那一圈切細，洞緣才能藏在塘岸底下
    kill = [f for f in bm.faces if ell((M @ f.calc_center_median()).x, (M @ f.calc_center_median()).y) < 1.07 ** 2]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(g.data); bm.free(); _GBVH.clear()
    print('POND PLACED', len(kill), round(z0, 2), flush=True)
if 'shrine' in AV:
    SC_ = Vector((-9.5, -131.5, 0)); clear_rect(SC_.x, SC_.y, 2.2, 2.2)
    r = load_root('ZN14_Shrine_v002.blend', 'ZN14_EarthShrine'); r.name = 'ZONE_SHRINE'
    zs = min(ground_z(SC_.x + dx, SC_.y + dy) for dx in (-1.1, 1.1) for dy in (-1.1, 1.1))
    r.location = (SC_.x, SC_.y, zs - .06); r.rotation_euler.z = math.radians(90)      # 廟口（-Y）轉向 +X，面向官道
    print('SHRINE PLACED', round(zs, 2), flush=True)
SHOTS.update({'PD1': ((-9.5, -122.5, 2.0), (-20, -115.5, -.2), 28), 'PD2': ((-27, -107, 5.5), (-19, -117, -.5), 24),
              'SH1': ((-1.5, -136.5, 1.6), (-9.5, -131.5, 1.0), 30), 'SH2': ((4, -146, 2.2), (-6, -128, 1.5), 24)})
# 12/16：已放好的 lions 檔要重新擺 → 先移除舊的再跑 lions
if 'relion' in AV:
    for o in list(bpy.data.objects):
        if o.name.startswith('ZONE_LION_') or (o.parent and o.parent.name.startswith('ZONE_LION_')): bpy.data.objects.remove(o, do_unlink=True)
# ---------------- 12/16：村口石獅 QB05 v002（Codex astra）：公母一對夾官道朝外，崩角舊獅倒在土地公廟旁 ----------------
if 'lions' in AV:
    LB = 'D:/chengtian/1-進行中/codex-a1-lions/out/A1_Lions_v002.blend'
    with bpy.data.libraries.load(LB, link=False) as (s_, d_): d_.objects = [n for n in s_.objects if n.startswith('Display') or n.endswith('_LOD0')]
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o)
    _rd = math.atan2(-5, -26)                    # 官道往南的方向
    _th = _rd + math.pi / 2                       # -Y 轉到路的方向
    _pp = Vector((26, -5, 0)).normalized()
    _c = Vector((0.0, -129.0, 0))
    _c = Vector((0.4, -127.6, 0)); SPOTS = {'QB05a_LionMale': (_c - _pp * 3.5, _th, 0, 0), 'QB05b_LionFemale': (_c + _pp * 3.5, _th, 0, 0),
             'QB05c_LionOld': (Vector((-9.3, -128.4, 0)), math.radians(90) + .35, math.radians(5), .09)}
    for o in list(bpy.data.objects):
        if o.name.startswith('Display') and o.parent is None:
            key = o.name.split('/')[-1].strip()
            if key not in SPOTS: continue
            p, rz, tilt, sink = SPOTS[key]; clear_rect(p.x, p.y, .7, .7)
            zg = min(ground_z(p.x + dx, p.y + dy) for dx in (-.3, .3) for dy in (-.3, .3))
            o.location = (p.x, p.y, zg - .03 - sink); o.rotation_euler = (tilt, 0, rz); o.name = 'ZONE_LION_' + key
            if 'Old' not in key: o.scale = (1.2, 1.2, 1.2)
            print('LION PLACED', key, round(p.x, 2), round(p.y, 2), round(zg, 2), flush=True)
SHOTS.update({'LI1': ((2.5, -142, 1.7), (-.5, -127, 1.0), 30),    # 從官道走進村口
              'LI2': ((-5.2, -125.2, 1.5), (-9.3, -128.6, .6), 30),  # 土地公廟旁的舊獅
              'LI3': ((-1.5, -131.2, 1.2), (-4.4, -128.0, .9), 30)})  # 公獅近看
# ---------------- 12/16：晾衣竿換成 Codex v006（真的衣服、軟布、長方形補丁）----------------
if 'laun6' in AV:
    LV = 'D:/chengtian/1-進行中/codex-a1-laundry/out/A1_Laundry_v006.blend'
    with bpy.data.libraries.load(LV, link=False) as (s_, d_): d_.objects = [n for n in s_.objects if n.startswith('LF01') and n.endswith('_LOD0')]
    for o in list(bpy.data.objects):
        if o.name.startswith('ZONE_PROP_') and '_LF01' in o.name and o.parent is None:
            kd = o.name.split('_')[-1]
            src = next((n for n in d_.objects if n is not None and n.name.startswith(kd)), None)
            if src is None: continue
            nw = src.copy(); sc.collection.objects.link(nw); nw.matrix_world = o.matrix_world.copy(); nw.name = 'ZONE_PROP_L6_' + kd
            for c in list(o.children_recursive) + [o]: bpy.data.objects.remove(c, do_unlink=True)
            print('LAUN6', kd, tuple(round(v, 2) for v in nw.location), flush=True)
# 12/16：H11、H13 兩副晾衣竿原本擠在兩棟房子中間的窄縫 → 移到各自西邊的大後院
if 'laumove' in AV:
    for nm, (x, y, rz) in {'ZONE_PROP_L6_LF01a': (30.0, -48.2, 0.0), 'ZONE_PROP_L6_LF01b': (32.4, -63.8, 0.12)}.items():
        o = bpy.data.objects.get(nm)
        if o is None: continue
        clear_rect(x, y, 1.9, .7)
        zg = min(ground_z(x + dx, y) for dx in (-1.6, 0, 1.6))
        o.location = (x, y, zg - .02); o.rotation_euler = (0, 0, rz); print('LAUMOVE', nm, round(zg, 2), flush=True)
# 12/16：晾衣竿鏡頭（自動找沒被擋住的一側）
if 'laushots' in AV:
    dg_ = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.parent is None and o.name.startswith('ZONE_PROP_') and 'LF01' in o.name:
            kd = 'LF01' + o.name.split('LF01')[1][:1]
            M = o.matrix_world; c = M.translation + Vector((0, 0, 1.1)); ny = (M.to_3x3() @ Vector((0, 1, 0))); ny.z = 0; ny.normalize()
            nx = (M.to_3x3() @ Vector((1, 0, 0))); nx.z = 0; nx.normalize()
            best = None
            for sgn in (1, -1):
                for sk in (0, .35, -.35, .6, -.6):
                    d = (ny * sgn + nx * sk).normalized(); start = c + d * .6
                    ok, loc, *_ = sc.ray_cast(dg_, start, d, distance=5.0)
                    free = 5.0 if not ok else (loc - start).length
                    if best is None or free > best[0] + .3: best = (free, d)
            fr, d = best; dist = max(2.6, min(4.6, fr - .3))
            SHOTS['LW_' + kd] = (tuple(c + d * dist + Vector((0, 0, .35))), tuple(c - Vector((0, 0, .1))), 30)
            print('LAUSHOT', kd, round(fr, 2), SHOTS['LW_' + kd], tuple(round(v,2) for v in c), flush=True)
# ---------------- 12/16：石獅換位置（使用者同意）：公母一對 → H04 樹後 L 院大宅門口；舊獅留土地公廟旁，半埋長苔 ----------------
_hc = Vector((-9.68, 19.21, 0)); _hf = (Vector((0, -6, 0)) - _hc).normalized(); _hp = Vector((-_hf.y, _hf.x, 0))
_door = _hc + _hf * 3.5
if 'lions2' in AV:
    th = math.atan2(_hf.x, -_hf.y)
    for key, side in (('QB05a_LionMale', 1), ('QB05b_LionFemale', -1)):
        o = bpy.data.objects.get('ZONE_LION_' + key)
        if o is None: continue
        if 'pairhide' in AV:   # H04 門前是市集攤位，放不下 → 公母一對先收起來，等決定新位置
            for ch in [o] + list(o.children_recursive): ch.hide_render = True; ch.hide_viewport = True
            print('LION2 hidden', key, flush=True); continue
        p = _door + _hf * 1.5 + _hp * 1.9 * side
        clear_rect(p.x, p.y, .6, .6)
        zg = min(ground_z(p.x + dx, p.y + dy) for dx in (-.3, .3) for dy in (-.3, .3))
        o.location = (p.x, p.y, zg - .03); o.rotation_euler = (0, 0, th); o.scale = (1.15, 1.15, 1.15)
        print('LION2', key, round(p.x, 2), round(p.y, 2), round(zg, 2), flush=True)
    o = bpy.data.objects.get('ZONE_LION_QB05c_LionOld')
    if o is not None:
        o.location.z -= .30; o.rotation_euler = (math.radians(9), math.radians(-4), o.rotation_euler.z)
        for ch in o.children_recursive:
            if ch.type != 'MESH': continue
            for i, m in enumerate(ch.data.materials):
                if m is None: continue
                m2 = m.copy(); m2.name = m.name + '_OldMoss'; ch.data.materials[i] = m2
                nt = m2.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if bs is None: continue
                src = bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
                geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
                nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 8
                tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
                ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(sep.outputs['Z'], ad.inputs[0]); nt.links.new(nz.outputs['Fac'], ad.inputs[1])
                ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = .55; ramp.inputs['From Max'].default_value = 1.05
                nt.links.new(ad.outputs[0], ramp.inputs['Value'])
                mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(ramp.outputs[0], mix.inputs['Factor'])
                if src is not None: nt.links.new(src, mix.inputs['A'])
                else: mix.inputs['A'].default_value = bs.inputs['Base Color'].default_value
                mn = nt.nodes.new('ShaderNodeTexNoise'); mn.inputs['Scale'].default_value = 40; nt.links.new(tc.outputs['Object'], mn.inputs['Vector'])
                mc = nt.nodes.new('ShaderNodeMix'); mc.data_type = 'RGBA'; nt.links.new(mn.outputs['Fac'], mc.inputs['Factor'])
                mc.inputs['A'].default_value = (.045, .065, .022, 1); mc.inputs['B'].default_value = (.11, .13, .045, 1)
                nt.links.new(mc.outputs['Result'], mix.inputs['B'])
                nt.links.new(mix.outputs['Result'], bs.inputs['Base Color'])
        print('OLDLION sunk+moss', flush=True)
SHOTS.update({'LH1': (tuple(_door + _hf * 11 + Vector((0, 0, 1.7)) + _hp * 1.5), tuple(_door + Vector((0, 0, 1.2))), 28),
              'LH2': (tuple(_door + _hf * 4.5 + _hp * 3.6 + Vector((0, 0, 1.4))), tuple(_door + _hf * 1.5 + _hp * 1.9 + Vector((0, 0, .8))), 32)})
# ---------------- 12/16：公母石獅 → 石拱橋東橋頭（使用者同意）：橋頭擺石獅鎮水護橋，面朝村子這側 ----------------
_BR = Vector((-46.3, -18, 0)); _bd = Vector((-25, -8, 0)).normalized(); _bs = Vector((-_bd.y, _bd.x, 0))
if 'lions3' in AV:
    th = math.atan2(-_bd.x, _bd.y)
    for key, side in (('QB05a_LionMale', -1), ('QB05b_LionFemale', 1)):
        o = bpy.data.objects.get('ZONE_LION_' + key)
        if o is None: continue
        for ch in [o] + list(o.children_recursive): ch.hide_render = False; ch.hide_viewport = False
        p = _BR - _bd * 10.4 + _bs * 1.95 * side
        clear_rect(p.x, p.y, .55, .55)
        zg = min(ground_z(p.x + dx, p.y + dy) for dx in (-.3, .3) for dy in (-.3, .3))
        o.location = (p.x, p.y, zg - .03); o.rotation_euler = (0, 0, th); o.scale = (1.1, 1.1, 1.1)
        print('LION3', key, round(p.x, 2), round(p.y, 2), round(zg, 2), flush=True)
SHOTS.update({'LB1': (tuple(_BR - _bd * 22 + _bs * 1.2 + Vector((0, 0, 1.8))), tuple(_BR - _bd * 8 + Vector((0, 0, .9))), 30),
              'LB2': (tuple(_BR - _bd * 13.5 + _bs * 3.5 + Vector((0, 0, 1.3))), tuple(_BR - _bd * 10.4 + Vector((0, 0, .8))), 30)})
# ---------------- 12/16：村子變密（使用者同意改落點）：民居山牆邊加附屬小屋（灶間 A1、倉房 A2）----------------
ANN_ = json.load(open(A1 + 'annex/annex_plan.json', encoding='utf-8')) if os.path.exists(A1 + 'annex/annex_plan.json') else []
if 'annex' in AV:
    AF = {'灶間': 'A1', '倉房': 'A2', '廂房': 'A3'}
    for k, a in enumerate(ANN_):
        cx, cy, ux, uy, hu, hv = a['rect']; fx, fy = a['face']
        clear_rect(cx, cy, max(hu, hv) + .6, max(hu, hv) + .6)
        path = A1 + 'annex/%s_core_rp.blend' % AF[a['kind']]
        with bpy.data.libraries.load(path, link=False) as (s_, d_):
            d_.objects = [n for n in s_.objects if not n.startswith(('Plane', 'Cube', 'Camera', 'Light', 'Sun', 'Point'))]
        root = bpy.data.objects.new('ANNEX_%s_%s' % (a['house'], AF[a['kind']]), None); sc.collection.objects.link(root)
        for o in d_.objects:
            if o is None or o.type not in ('MESH', 'CURVE', 'EMPTY'): continue
            sc.collection.objects.link(o)
            if o.parent is None: o.parent = root
        cs = [(cx + u * ux - v * uy, cy + u * uy + v * ux) for u in (-hu, hu) for v in (-hv, hv)]
        zg = min(ground_z(x_, y_) for x_, y_ in cs)
        root.location = (cx, cy, zg - .04); root.rotation_euler.z = math.atan2(fx, -fy)
        print('ANNEX', a['house'], a['kind'], round(cx, 1), round(cy, 1), round(zg, 2), flush=True)
SHOTS['AN1'] = ((-1.5, -64, 2.0), (-7.5, -51.7, 1.6), 30)       # 主路往北看 H21 灶間
SHOTS.update({'AN2': ((44, -78, 24), (20, -46, 0), 32),      # 東邊民居群，斜上方看
              'AN3': ((-18, -92, 22), (2, -62, 0), 32),      # 主路南段 H21–H24
              'AN4': ((-2, 30, 24), (2, 50, 0), 32)})        # 北路 H16、H17
# ---------------- 12/16 院牆：有附屬小屋的民居，屋後ㄇ字形後院牆（annex/walls_plan.py 算位置）----------------
if 'walls' in AV:
    with bpy.data.libraries.load(A1 + 'annex/YW_Seg_v001.blend', link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if n == 'YW_Seg']
    seg = d_.objects[0]; WP = json.load(open(A1 + 'annex/walls_plan.json'))
    for k, w_ in enumerate(WP):
        o = seg if k == 0 else bpy.data.objects.new('ZONE_WALL_%03d' % k, seg.data)
        if k == 0: o.name = 'ZONE_WALL_000'
        sc.collection.objects.link(o)
        hx, hy = math.cos(w_['rot']) * w_['len'] / 2, math.sin(w_['rot']) * w_['len'] / 2
        zg = min(ground_z(w_['x'] + hx, w_['y'] + hy), ground_z(w_['x'] - hx, w_['y'] - hy), ground_z(w_['x'], w_['y']))
        o.location = (w_['x'], w_['y'], zg - .08); o.rotation_euler = (0, 0, w_['rot']); o.scale = (w_['len'] / 2.0 * 1.04, 1, 1)
        clear_rect(w_['x'], w_['y'], w_['len'] / 2 + .2, w_['len'] / 2 + .2) if False else None
    print('WALLS PLACED', len(WP), flush=True)
# ---------------- 12/16 加稻田：照現有稻田格往東、往南擴（annex/paddy_plan.py），整組複製第一塊田（泥面、水、田埂、稻叢）----------------
if 'paddy2' in AV:
    SRC = (22.0, -105.0); src_objs = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(('V_Paddy', 'V_RiceRidge')):
            b = [o.matrix_world @ Vector(c) for c in o.bound_box]; mx_ = sum(v.x for v in b) / 8; my_ = sum(v.y for v in b) / 8
            if abs(mx_ - SRC[0]) < 7.6 and abs(my_ - SRC[1]) < 8.1: src_objs.append(o)
    z_src = -0.05 - .0; nP = 0
    for cx, cy in json.load(open(A1 + 'annex/paddy_plan.json')):
        zs = [ground_z(cx + u, cy + v) for u in (-7, -3.5, 0, 3.5, 7) for v in (-7.5, -3.75, 0, 3.75, 7.5)]
        if max(zs) - min(zs) > .6: print('PADDY SKIP slope', cx, cy, round(max(zs) - min(zs), 2)); continue
        for o in list(bpy.data.objects):     # 田裡的樹、竹、草全部清掉
            if o.type != 'MESH' or o.name.startswith(('Ground', 'V_Ground2', 'Terrain', 'V_CreekBed', 'ZN', 'STORY_', 'H', 'V_Paddy', 'V_RiceRidge', 'ZONE_', 'ANNEX')): continue
            b = [o.matrix_world @ Vector(c) for c in o.bound_box]; mx_ = sum(v.x for v in b) / 8; my_ = sum(v.y for v in b) / 8
            if abs(mx_ - cx) < 8 and abs(my_ - cy) < 8.5 and max(max(v.x for v in b) - min(v.x for v in b), max(v.y for v in b) - min(v.y for v in b)) < 30:
                bpy.data.objects.remove(o, do_unlink=True)
        clear_rect(cx, cy, 7.4, 7.9)
        z0_ = sorted(zs)[len(zs) // 2] + .04; dz = z0_ - z_src      # 田面放在地面中位高度，田裡的地面壓到田面以下（不再像浮起來的托盤）
        for gn_ in ('Ground', 'V_Ground2', 'Terrain', 'V_GroundCover'):
            go_ = bpy.data.objects.get(gn_)
            if not go_ or go_.type != 'MESH': continue
            M_ = go_.matrix_world; Mi_ = M_.inverted(); nv_ = 0
            for v_ in go_.data.vertices:
                w_ = M_ @ v_.co; ex_, ey_ = abs(w_.x - cx), abs(w_.y - cy)
                if ex_ < 9.0 and ey_ < 9.5:
                    t_ = max(0, max(ex_ - 7.0, ey_ - 7.5)) / 2.0          # 田內 1、外圈 2 m 漸變
                    zt_ = z0_ - .08 if t_ <= 0 else (z0_ - .08) * (1 - t_) + w_.z * t_
                    if w_.z > zt_: w_.z = zt_; v_.co = Mi_ @ w_; nv_ += 1
            go_.data.update()
        for o in src_objs:
            c = o.copy(); sc.collection.objects.link(c); c.name = 'ZONE_PAD_' + o.name
            c.location = o.location + Vector((cx - SRC[0], cy - SRC[1], dz))
        nP += 1
    print('PADDIES ADDED', nP, flush=True)
SHOTS.update({'GE1': ((84, -56, 3.5), (72, -68, 1.2), 30), 'PD1': ((95, -170, 30), (62, -110, 0), 34), 'PD2': ((105, -40, 26), (75, -80, 0), 34)})
# ---------------- 12/16 柿子樹（broadleaf JV=P 晚秋版）種在幾戶的後院裡 ----------------
if 'persim' in AV:
    with bpy.data.libraries.load('D:/chengtian/4-素材與快取/bark-sample/broadleaf_J_pk4.blend', link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if n.startswith(('Leaves', 'Limb', 'Persimmons', 'Twigs'))]
    PK = [o for o in d_.objects if o is not None]
    _src = open(A1 + 'annex/annex_plan.py', encoding='utf-8').read(); _g = {}
    exec(_src[:_src.index('RECTS = ')].replace('from PIL import Image, ImageDraw, ImageFont', ''), _g)
    import random as _r; _rr = _r.Random(16)
    for k, hn in enumerate(('H08', 'H10', 'H15', 'H21', 'H24', 'H17')):
        x, y, fx, fy, w, d = _g['frame'](_g['HS'][int(hn[1:]) - 1])
        u, v = -d / 2 - 2.3, _rr.uniform(-1, 1) * w * .25
        px, py = x + u * fx - v * fy, y + u * fy + v * fx
        root = bpy.data.objects.new('ZONE_PERSIM_' + hn, None); sc.collection.objects.link(root)
        for o in PK:
            c = o if k == 0 else o.copy()
            if c.name not in sc.collection.objects: sc.collection.objects.link(c)
            c.parent = root
        sc_ = _rr.uniform(.52, .62)
        root.location = (px, py, ground_z(px, py) - .05); root.rotation_euler.z = _rr.uniform(0, 6.28); root.scale = (sc_, sc_, sc_)
        print('PERSIM', hn, round(px, 1), round(py, 1), round(sc_, 2), flush=True)
# ---------------- 12/16 院牆灰泥太黃：降飽和、提亮，跟主屋白牆一致 ----------------
if 'walltint' in AV:
    w0 = bpy.data.objects.get('ZONE_WALL_000')
    for m in {s_.material for s_ in w0.material_slots if s_.material}:
        if 'Plaster' not in m.name or not m.use_nodes: continue
        nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bs or not bs.inputs['Base Color'].is_linked: continue
        lk = bs.inputs['Base Color'].links[0]; src = lk.from_socket
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .42; hs.inputs['Value'].default_value = 1.12
        nt.links.remove(lk); nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], bs.inputs['Base Color'])
        print('WALLTINT', m.name, flush=True)
# ---------------- 12/16 田邊：Codex 的看田草寮、掛稻架、稻束堆（QF v003）放在稻田旁的空地，稻架順著田邊 ----------------
if 'fieldprops' in AV:
    _src = open(A1 + 'annex/annex_plan.py', encoding='utf-8').read(); _g = {}
    exec(_src[:_src.index('KINDS = ')].replace('from PIL import Image, ImageDraw, ImageFont', ''), _g)
    CELLS = [(22 + 15 * i, -105 - 16 * j) for i in range(3) for j in range(3)] + [(22, -153)] + [tuple(c) for c in json.load(open(A1 + 'annex/paddy_plan.json'))]
    CELLS = [c for c in CELLS if any(o.name.startswith(('V_Paddy', 'ZONE_PAD_V_Paddy')) and abs(o.matrix_world.translation.x - c[0]) < 2 and abs(o.matrix_world.translation.y - c[1]) < 2 for o in bpy.data.objects)] or CELLS
    def in_pad(x, y, m=.9): return any(abs(x - cx) < 7 + m and abs(y - cy) < 7.5 + m for cx, cy in CELLS)
    def edge(x, y):     # 最近的田邊：距離、田邊方向角
        best = (1e9, 0)
        for cx, cy in CELLS:
            dx, dy = abs(x - cx) - 7, abs(y - cy) - 7.5
            if dx > dy and abs(y - cy) < 7.5: best = min(best, (dx, math.pi / 2))
            elif dy >= dx and abs(x - cx) < 7: best = min(best, (dy, 0.0))
        return best
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-fieldhut/out/A1_FieldHut_v003.blend', link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if n.endswith('_LOD0')]
    QF = {o.name[:5]: o for o in d_.objects if o is not None}
    WANT = [('QF01a', 3.2), ('QF01b', 2.6), ('QF02a', 3.0), ('QF02a', 3.0), ('QF02a', 3.0), ('QF02b', 1.8), ('QF02b', 1.8), ('QF02c', 1.4), ('QF02c', 1.4), ('QF02c', 1.4)]
    used = []; import random as _r; R_ = _r.Random(7)
    cand = [(x, y) for x in range(5, 96) for y in range(-162, -32)]; R_.shuffle(cand)
    for k, (key, rad) in enumerate(WANT):
        for x, y in cand:
            if in_pad(x, y, rad * .6 + .4): continue
            dist, ang = edge(x, y)
            if not (rad * .55 + .9 < dist < rad * .55 + 2.2): continue
            if any(math.hypot(x - ux, y - uy) < 14 for ux, uy in used): continue
            pts = [(x + rad * math.cos(t), y + rad * math.sin(t)) for t in (0, 1.57, 3.14, 4.71)] + [(x, y)]
            if not _g['free'](pts): continue
            if any(math.hypot(x - r[0], y - r[1]) < max(r[4], r[5]) + 6 for r in _g['RECTS']): continue
            zs = [ground_z(px, py) for px, py in pts]
            if max(zs) - min(zs) > .5: continue
            o = QF[key] if QF[key].name not in sc.collection.objects else QF[key].copy()
            sc.collection.objects.link(o); o.name = 'ZONE_FIELD_%s_%d' % (key, k)
            clear_rect(x, y, rad, rad)
            o.location = (x, y, min(zs) - .03); o.rotation_euler = (0, 0, ang + (0 if key.startswith('QF02') and key != 'QF02c' else R_.uniform(0, 6.28)))
            used.append((x, y)); print('FIELDPROP', key, x, y, round(ang, 2), flush=True); break
    if used:
        ux, uy = used[0]; SHOTS['FP1'] = ((ux + 9, uy - 11, 4.5), (ux, uy, 1.4), 32)
        ux, uy = used[2]; SHOTS['FP2'] = ((ux + 8, uy - 9, 3.5), (ux, uy, 1.0), 32)
# ---------------- 12/17 桑樹（broadleaf JV=S 拳桑）：沿稻田外圍成排種，株距約 3 m ----------------
# ---------------- 12/17 稻田收成 4×4＝16 塊（使用者：田太多）：東邊散的拿掉、補回草皮；南邊缺的補成整片 ----------------
G16 = [(22 + 15 * i, -105 - 16 * j) for i in range(4) for j in range(4)]
if 'paddy16' in AV:
    import numpy as np
    def ctr(o): b = [o.matrix_world @ Vector(c) for c in o.bound_box]; return sum(b, Vector()) / 8
    bpy.context.view_layer.update(); pads = [(o, ctr(o)) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('V_Paddy', 'ZONE_PAD_V_Paddy'))]
    ing = lambda c, g: abs(c.x - g[0]) < 3 and abs(c.y - g[1]) < 3
    have = [g for g in G16 if any(ing(c, g) for _, c in pads)]; FREE = [(round(c.x), round(c.y)) for _, c in pads if not any(ing(c, g) for g in G16)]; NEW = [g for g in G16 if g not in have]
    print('P16 have', len(have), 'free', FREE, 'new', NEW, flush=True)
    don = {}      # 草皮樣本：取一塊長滿草的地
    for nm in ('V_Ground2_E', 'V_GroundCover_E'):
        o = bpy.data.objects[nm]; n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); don[nm] = co[(abs(co[:, 0] - 82) < 7.4) & (abs(co[:, 1] + 137) < 7.9)].copy(), np.nonzero((abs(co[:, 0] - 82) < 7.4) & (abs(co[:, 1] + 137) < 7.9))[0]
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name.startswith('ZONE_PAD_'):
            c = ctr(o)
            if any(abs(c.x - f[0]) < 8.2 and abs(c.y - f[1]) < 8.7 for f in FREE) and not any(abs(c.x - g[0]) < 7.6 and abs(c.y - g[1]) < 8.1 for g in G16): bpy.data.objects.remove(o, do_unlink=True)
    SRC = (22.0, -105.0); src_objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('V_Paddy', 'V_RiceRidge')) and abs(ctr(o).x - SRC[0]) < 7.6 and abs(ctr(o).y - SRC[1]) < 8.1]
    for cx, cy in NEW:
        zs = sorted(ground_z(cx + u, cy + v) for u in (-7, -3.5, 0, 3.5, 7) for v in (-7.5, -3.75, 0, 3.75, 7.5)); z0_ = zs[len(zs) // 2] + .04; print('P16 new', cx, cy, 'slope', round(zs[-1] - zs[0], 2), 'z', round(z0_, 2), flush=True)
        for o in list(bpy.data.objects):
            if o.type != 'MESH' or o.name.startswith(('Ground', 'V_Ground2', 'Terrain', 'V_CreekBed', 'V_GroundCover', 'STORY_', 'V_Paddy', 'V_RiceRidge', 'ZONE_PAD')): continue
            c = ctr(o); d = o.matrix_world.to_3x3() @ Vector(o.bound_box[6]) - o.matrix_world.to_3x3() @ Vector(o.bound_box[0])
            if abs(c.x - cx) < 8 and abs(c.y - cy) < 8.5 and max(abs(d.x), abs(d.y)) < 30:
                top = o
                while top.parent: top = top.parent
                if top.name.startswith(('ZONE_', 'STORY_', 'ZN')) and not top.name.startswith('ZONE_FIELD'): print('P16 KEEP?', o.name, top.name, flush=True); continue
                print('P16 rm', o.name, flush=True); bpy.data.objects.remove(o, do_unlink=True)
        clear_rect(cx, cy, 7.4, 7.9, keep=('Ground', 'V_Ground2', 'Terrain', 'V_CreekBed', 'ZN', 'STORY_', 'H', 'ZONE_', 'V_Paddy', 'V_RiceRidge'))
        for gn_ in ('Ground', 'V_Ground2', 'V_Ground2_E', 'V_GroundCover_E'):
            go_ = bpy.data.objects.get(gn_); M_ = go_.matrix_world; Mi_ = M_.inverted()
            for v_ in go_.data.vertices:
                w_ = M_ @ v_.co; ex_, ey_ = abs(w_.x - cx), abs(w_.y - cy)
                if ex_ < 9.5 and ey_ < 10.0 and not any(abs(w_.x - g[0]) < 7.2 and abs(w_.y - g[1]) < 7.7 for g in have):
                    t_ = min(1, max(0, max(ex_ - 7.3, ey_ - 7.8)) / 2.2); w_.z = (z0_ - .08) * (1 - t_) + w_.z * t_; v_.co = Mi_ @ w_      # 高的削、低的填
            go_.data.update()
        for o in src_objs:
            c = o.copy(); sc.collection.objects.link(c); c.name = 'ZONE_PAD_' + o.name; c.location = o.location + Vector((cx - SRC[0], cy - SRC[1], z0_ + .05))
        have.append((cx, cy))
    for o in list(bpy.data.objects):      # 田中央的竹叢
        if o.type == 'MESH' and o.name.startswith(('Bamboo_Clump', 'V_Bamboo')):
            c = ctr(o)
            if any(abs(c.x - g[0]) < 8.2 and abs(c.y - g[1]) < 8.7 for g in G16): print('P16 bamboo', o.name, flush=True); bpy.data.objects.remove(o, do_unlink=True)
    _GBVH.clear()
    KEY = {'FLOAT_VECTOR': ('vector', 3, np.float32), 'FLOAT': ('value', 1, np.float32), 'INT': ('value', 1, np.int32)}
    for nm, (dco, di) in don.items():      # 空出來的地：補回草
        o = bpy.data.objects[nm]; me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); keep = np.ones(n, bool)
        for fx, fy in FREE: keep &= ~((abs(co[:, 0] - fx) < 7.4) & (abs(co[:, 1] - fy) < 7.9))
        inD = np.nonzero(keep & (abs(co[:, 0] - 82) < 7.4) & (abs(co[:, 1] + 137) < 7.9))[0]; parts = [co[keep]]; idx = [np.nonzero(keep)[0]]
        for k, (fx, fy) in enumerate(FREE):
            q = co[inD].copy(); sx, sy = (1, 1) if k % 2 else (-1, -1); q[:, 0] = fx + (q[:, 0] - 82) * sx; q[:, 1] = fy + (q[:, 1] + 137) * sy; q[:, 2] = [ground_z(float(a), float(b)) for a, b in q[:, :2]]; parts.append(q); idx.append(inD)
        P_ = np.concatenate(parts); I_ = np.concatenate(idx); m2 = bpy.data.meshes.new(nm + '_16'); m2.vertices.add(len(P_)); m2.vertices.foreach_set('co', P_.astype(np.float32).ravel())
        for a in me.attributes:
            if a.domain != 'POINT' or a.name == 'position' or a.name.startswith('.') or a.data_type not in KEY: continue
            key, w_, dt = KEY[a.data_type]; buf = np.empty(n * w_, dt); a.data.foreach_get(key, buf); m2.attributes.new(a.name, a.data_type, 'POINT').data.foreach_set(key, buf.reshape(n, w_)[I_].ravel())
        for mm in me.materials: m2.materials.append(mm)
        o.data = m2; print('P16 grass', nm, n, '->', len(P_), flush=True)
    bpy.context.view_layer.update(); SHOTS['PP1'] = ((95, -185, 34), (48, -128, 0), 30); SHOTS['PP2'] = ((66, -84, 2.2), (84, -108, .6), 28)
# ---------------- 12/17 溪中小島（使用者喜歡設計圖左邊「兩股水夾一塊小島」）：石堰下游分一股往西，繞過小島再合流往西南渡口；只踏腳石、不加橋 ----------------
SHOTS.update({'OV1': ((0, -190, 85), (0, -40, 0), 26), 'H1': ((40, -64, 1.7), (20, -32, 4), 24), 'E2': ((15, -106, 1.7), (-3, -80, 2.5), 24), 'IS1': ((-22, -152, 50), (-62, -126, -1), 26), 'IS2': ((-33.5, -119, 1.9), (-60, -112, -.2), 26), 'IS3': ((-31, -84, 3.2), (-58, -118, -.6), 26), 'IS4': ((-96, -150, 5.5), (-62, -122, 0), 28)})
if 'islet' in AV:
    import numpy as np, random as _r; sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit'); import ct_mats as K; from mathutils import noise
    R_ = _r.Random(91); _ns = {}; _s = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read(); exec(_s[_s.index('CREEK = '):_s.index('FOOTPATHS')], _ns); CK = _ns['CREEK']
    WST = [(-38, -87), (-50, -97), (-63, -108), (-74, -122), (-81, -138), (-87, -155), (-96, -176)]
    def smooth(P, n=10):
        p = [P[0]] + P + [P[-1]]; o = []
        for i in range(1, len(p) - 2):
            for k in range(n): t = k / n; o.append(tuple(.5 * (2 * p[i][j] + (p[i + 1][j] - p[i - 1][j]) * t + (2 * p[i - 1][j] - 5 * p[i][j] + 4 * p[i + 1][j] - p[i + 2][j]) * t * t + (3 * p[i][j] - p[i - 1][j] - 3 * p[i + 1][j] + p[i + 2][j]) * t ** 3) for j in (0, 1)))
        return o + [P[-1]]
    WS = smooth(WST)
    def pdn(x, y, P):
        d = np.full(x.shape, 1e9)
        for (ax, ay), (bx, by) in zip(P, P[1:]): dx, dy = bx - ax, by - ay; t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * dx, y - ay - t * dy))
        return d
    ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); nzv = lambda x, y, f, s: np.array([noise.fractal(Vector((a * f, b * f, s)), 1, 2, 3) for a, b in zip(x, y)])
    INR = lambda x, y: (x > -125) & (x < -28) & (y < -84) & (y > -212)
    WL = lambda y: -.85 - .25 * ss(120, 200, -y)      # 水面：往下游微降（原本下游會往上爬）
    def H_(x, y, z):      # 新地形
        n1 = nzv(x, y, .11, 3); n2 = nzv(x, y, .33, 8); dm = pdn(x, y, CK); dw = pdn(x, y, WS) + .9 * n1 + .4 * n2; dm2 = dm + (.9 * n1 + .4 * n2) * ss(112, 124, -y); dn = np.minimum(dm, dw); far = ss(116, 140, -y)
        natural = z + 1.9 * (1 - ss(4.7, 6.2, dm))      # 原本沒挖溪時的高度
        base = np.minimum(natural, .12 + np.maximum(0, dn - 8) * .16 + .25 * n1); base = natural * (1 - far) + base * far
        isl = ss(0, 4, dm - 5.5) * ss(0, 4, dw - 4.5) * (pdn(x, y, [(-58, -112), (-62, -124), (-70, -138), (-80, -156)]) < 13); base = base + isl * (.28 + .34 * n1)
        bed = WL(y) - 1.0 + .22 * n2; cm = 1 - ss(4.7 - .6 * far, 6.2 + 1.2 * far, dm2); cw = 1 - ss(2.4, 5.8, dw); c = np.maximum(cm, cw); return base * (1 - c) + np.minimum(bed, base) * c
    g = bpy.data.objects['Ground']; bm = bmesh.new(); bm.from_mesh(g.data); M = g.matrix_world
    fs = [f for f in bm.faces if (lambda c: -110 < c.x < -29 and -205 < c.y < -85.5)(M @ f.calc_center_median())]; bmesh.ops.subdivide_edges(bm, edges=list({e for f in fs for e in f.edges}), cuts=2, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(g.data); bm.free(); g.data.update()
    n = len(g.data.vertices); co = np.empty(n * 3, np.float32); g.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); old_g = {}; _GBVH.clear(); ground_z(0, 0)
    MOV = []      # 先記住每樣東西原本離地多高
    for o in bpy.data.objects:
        if o.parent is not None or o.type not in ('MESH', 'EMPTY', 'LIGHT'): continue
        if o.type == 'MESH':
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if max(b.x for b in bb) - min(b.x for b in bb) > 30: continue
            c = sum(bb, Vector()) / 8
        else: c = o.matrix_world.translation
        if -125 < c.x < -28 and -212 < c.y < -84: MOV.append((o, c.x, c.y, ground_z(c.x, c.y)))
    m = INR(co[:, 0], co[:, 1]); x, y, z = co[m, 0].astype(float), co[m, 1].astype(float), co[m, 2].astype(float); ed = np.minimum.reduce([ss(-28, -34, x * 1) if False else ss(28, 33, -x), ss(84, 90, -y)]); nzz = H_(x, y, z); co[m, 2] = z * (1 - ed) + nzz * ed; g.data.vertices.foreach_set('co', co.ravel()); g.data.update(); _GBVH.clear()
    ca = g.data.color_attributes['Col']; lv = np.empty(len(g.data.loops), np.int32); g.data.loops.foreach_get('vertex_index', lv); VC = np.empty(len(lv) * 4, np.float32); ca.data.foreach_get('color', VC); VC = VC.reshape(-1, 4); wet = np.zeros(n, bool); wet[np.nonzero(m)[0]] = co[m, 2] < WL(y) + .10; mud = np.zeros(n, bool); mud[np.nonzero(m)[0]] = (co[m, 2] < WL(y) + .62) & (np.minimum(pdn(x, y, CK), pdn(x, y, WS)) < 8.5); VC[mud[lv]] = (.115, .105, .062, 1); VC[wet[lv]] = (.085, .085, .055, 1); ca.data.foreach_set('color', VC.ravel())
    print('ISL ground', n, 'wet', int(wet.sum()), flush=True)
    dw1 = lambda x, y: float(pdn(np.array([x]), np.array([y]), WS)[0]); dm1 = lambda x, y: float(pdn(np.array([x]), np.array([y]), CK)[0]); rmn = 0; mv = 0
    for o, cx, cy, z0 in MOV:
        if o.name.startswith(('Creek', 'V_', 'Camera')) and not o.name.startswith(('V_Bamboo', 'V_FOREST')): continue
        big = o.name.startswith(('Bamboo', 'TR', 'V_Bamboo', 'V_FOREST', 'QP'))
        if big and (dw1(cx, cy) < (8.6 if 'Bamboo' in o.name else 6.5) or (cy < -116 and dm1(cx, cy) < 6.2)): print('ISL rm', o.name, flush=True) if rmn < 25 else None; bpy.data.objects.remove(o, do_unlink=True); rmn += 1; continue
        d = ground_z(cx, cy) - z0
        if abs(d) > .02 and (big or dm1(cx, cy) > 7): o.location.z += d; mv += 1
    print('ISL objects removed', rmn, 'moved', mv, flush=True)
    for nm in ('V_Ground2', 'V_Ground2_E', 'V_GroundCover', 'V_GroundCover_E', 'V_BankPlants'):      # 草：水裡的拿掉，其他貼回新地面
        o = bpy.data.objects.get(nm)
        if not o: continue
        bm = bmesh.new(); bm.from_mesh(o.data); kill = []
        for v in bm.verts:
            if -125 < v.co.x < -28 and -212 < v.co.y < -86:
                q = ground_z(v.co.x, v.co.y)
                if q < WL(np.array(v.co.y)) + .06: kill.append(v)
                else: v.co.z = q
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); print('ISL grass', nm, 'cut', len(kill), flush=True)
    ck = bpy.data.objects['Creek']; bm = bmesh.new(); bm.from_mesh(ck.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < -86], context='FACES'); lf = min(bm.faces, key=lambda f: f.calc_center_median().y); SA, SB = [v.co.copy() for v in sorted(lf.verts, key=lambda v: v.co.y)[:1] + [min((v for v in lf.verts if v.co.x < lf.calc_center_median().x), key=lambda v: v.co.y)]]; ymin = -84.0; bm.to_mesh(ck.data); bm.free()
    bm = bmesh.new(); vm = {}      # 水面：兩股合成一張，不重疊
    def V_(i, j):
        if (i, j) not in vm: yy = j * .8; vm[(i, j)] = bm.verts.new((i * .8, yy, float(WL(np.array(yy)))))
        return vm[(i, j)]
    gi, gj = np.meshgrid(np.arange(-172, -35), np.arange(-262, int(ymin / .8) + 1)); px, py = (gi.ravel() + .5) * .8, (gj.ravel() + .5) * .8; ok = (np.minimum(pdn(px, py, CK), pdn(px, py, WS) + .4) < 7.6) & (py < ymin)
    for i, j in zip(gi.ravel()[ok], gj.ravel()[ok]): bm.faces.new((V_(i, j), V_(i + 1, j), V_(i + 1, j + 1), V_(i, j + 1)))
    e_ = (SB - SA).normalized(); nn_ = Vector((-e_.y, e_.x, 0)); nn_ = nn_ if nn_.y > 0 else -nn_; print('ISL seam', tuple(SA), tuple(SB), flush=True)      # 沿上游水面最後一條邊切齊，中間不留縫
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=SA, plane_no=nn_, clear_outer=True)
    wo = K.mesh_obj(bm, 'ZONE_ISL_Water', bpy.data.materials['Water']);
    if wo.data.polygons[0].normal.z < 0: wo.data.flip_normals()      # 水面一定要朝上，反了會像鏡子
    print('ISL nz', round(wo.data.polygons[0].normal.z, 2), end=' '); print('ISL water', len(wo.data.polygons), 'joint y', round(ymin, 2), flush=True)
    src = bpy.data.objects['V_CreekCobbles']; sn = len(src.data.vertices); P = []      # 溪底卵石
    while len(P) < 15000:
        a, b = R_.uniform(-110, -34), R_.uniform(-180, -86)
        if min(dm1(a, b) if b < -122 else 99, dw1(a, b)) < 4.6: P.append((a, b, ground_z(a, b) + .02))
    me = bpy.data.meshes.new('ZONE_ISL_Cobbles'); me.vertices.add(len(P)); me.vertices.foreach_set('co', np.array(P, np.float32).ravel()); pk = np.random.RandomState(4).randint(0, sn, len(P))
    for a, (key, w, dt) in {'siz': ('value', 1, np.float32), 'pid': ('value', 1, np.int32), 'rot': ('vector', 3, np.float32)}.items():
        A_ = src.data.attributes[a]; buf = np.empty(sn * w, dt); A_.data.foreach_get(key, buf); me.attributes.new(a, A_.data_type, 'POINT').data.foreach_set(key, buf.reshape(sn, w)[pk].ravel())
    co_ = bpy.data.objects.new('ZONE_ISL_Cobbles', me); sc.collection.objects.link(co_); co_.modifiers.new('GN', 'NODES').node_group = next(q for q in src.modifiers if q.type == 'NODES').node_group
    BS = K.stone('ISL_Boulder', ((.060, .055, .045), (.24, .215, .17)), .05, .0, .35, 130); K.mossify(BS, .42, .12); PR = []      # 大石：八顆，稜角＋層理
    for q in range(8):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1); sd = Vector((q * 7.3, q * 3.1, 2)); ax = (R_.uniform(.85, 1.2), R_.uniform(.7, .95), R_.uniform(.5, .72)); cuts = [(Vector((R_.gauss(0, 1), R_.gauss(0, 1), R_.gauss(0, .8))).normalized(), R_.uniform(.62, .86)) for _ in range(9)]
        for v in bm.verts:
            p = v.co.copy()
            for nn, dd in cuts:
                e = p.dot(nn) - dd
                if e > 0: p -= nn * e * .88
            p *= 1 + .10 * noise.fractal(p * 1.3 + sd, 1, 2, 4) + .022 * noise.fractal(p * 7 + sd, 1, 2, 4); v.co = Vector((p.x * ax[0], p.y * ax[1], p.z * ax[2]))
        o = K.mesh_obj(bm, 'ISL_BoulderProto%d' % q, BS); PR.append(o.data); bpy.data.objects.remove(o, do_unlink=True)
    SP = []      # 踏腳石：頂面踩得上去的平石，原點在頂面
    for q in range(5):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1); sd = Vector((q * 5.1, 40, q)); cuts = [(Vector((math.cos(a), math.sin(a), R_.uniform(-.1, .25))).normalized(), R_.uniform(.66, .98)) for a in [R_.uniform(0, 6.283) for k_ in range(R_.randrange(5, 8))]]
        for v in bm.verts:
            p = v.co.copy(); p = Vector((p.x * 1.25, p.y * 1.25, p.z))
            for nn, dd in cuts:
                e = p.dot(nn) - dd
                if e > 0: p -= nn * e * .9
            p += Vector((p.x, p.y, 0)) * .05 * noise.fractal(p * 1.6 + sd, 1, 2, 4); top_ = .30 + .030 * noise.fractal(Vector((p.x * 1.5, p.y * 1.5, q)), 1, 2, 4) - .05 * max(0, math.hypot(p.x, p.y) - .6)
            if p.z > top_: p.z = top_ + (p.z - top_) * .04
            fl = 1 + .45 * max(0, .25 - p.z); v.co = Vector((p.x * fl, p.y * fl, (p.z - .32) * .72))
        o = K.mesh_obj(bm, 'ISL_StepProto%d' % q, BS); SP.append(o.data); bpy.data.objects.remove(o, do_unlink=True)
    nb = 0
    def rock(x, y, s, sink=.25, q=None):
        global nb
        o = bpy.data.objects.new('ZONE_ISL_Rock_%03d' % nb, PR[R_.randrange(8) if q is None else q]); sc.collection.objects.link(o); o.scale = (s, s * R_.uniform(.85, 1.1), s * R_.uniform(.8, 1.1)); o.rotation_euler = (R_.uniform(-.2, .2), R_.uniform(-.2, .2), R_.uniform(0, 6.28)); o.location = (x, y, ground_z(x, y) + s * (.55 - sink)); nb += 1
    for x, y, s in ((-46.5, -99.5, 1.9), (-49.0, -101.8, 1.35), (-44.6, -97.6, 1.15), (-48.4, -98.0, .9), (-51.6, -103.6, 1.0), (-45.8, -101.9, .75), (-43.4, -96.0, .6)): rock(x, y, s)      # 島頭：把水劈開的大石
    for x, y, s in ((-52.6, -101.6, .8), (-47.6, -104.2, .9), (-54.4, -105.4, .7), (-44.0, -100.6, .55), (-50.2, -99.4, .6)): rock(x, y, s)
    for k in range(150):      # 兩岸和水裡：三五成群
        a, b = R_.uniform(-100, -36), R_.uniform(-172, -90); d = min(dm1(a, b) if b < -112 else 99, dw1(a, b) + .6)
        if not 2.6 < d < 7.2: continue
        s = R_.uniform(.45, 1.25); rock(a, b, s)
        for _ in range(R_.randrange(1, 4)): u = R_.uniform(0, 6.28); r = s * R_.uniform(1.1, 1.9); rock(a + math.cos(u) * r, b + math.sin(u) * r, s * R_.uniform(.25, .55))
    p0, p1 = Vector((-36.6, -112.2)), Vector((-54.2, -116.4)); L_ = (p1 - p0).length; k = 0; t = .2      # 踏腳石
    while t < L_:
        q = p0.lerp(p1, t / L_) + Vector((R_.uniform(-.10, .10), R_.uniform(-.30, .30))); w = float(WL(np.array(q.y))); gz_ = ground_z(q.x, q.y)
        sz = R_.uniform(.42, .60); o = bpy.data.objects.new('ZONE_ISL_Step_%02d' % k, SP[k % 5]); sc.collection.objects.link(o); top = max(w + .17, gz_ + .06) + R_.uniform(-.02, .03); dz_ = max(.45, top - min(gz_, w) + .25); o.scale = (sz, sz * R_.uniform(.85, 1.05), dz_); o.rotation_euler.z = R_.uniform(0, 6.28); o.location = (q.x, q.y, top); k += 1; t += R_.uniform(.98, 1.20)
    print('ISL rocks', nb, 'steps', k, flush=True)
    BP = bpy.data.objects['V_BankPlants']; bn = len(BP.data.vertices); P = []; tries = 0      # 水邊補草：長在水線上一點
    while len(P) < 5200 and tries < 400000:
        tries += 1; a, b = R_.uniform(-112, -33), R_.uniform(-182, -90)
        if min(dm1(a, b), dw1(a, b)) > 10.5 or noise.noise(Vector((a * .35, b * .35, 7))) < -.22: continue
        q = ground_z(a, b); e = q - float(WL(np.array(b)))
        if .04 < e < 1.25 and R_.random() < (1 if e < .7 else .45): P.append((a, b, q - .01))
    me = bpy.data.meshes.new('ZONE_ISL_BankPlants'); me.vertices.add(len(P)); me.vertices.foreach_set('co', np.array(P, np.float32).ravel()); pk = np.random.RandomState(8).randint(0, bn, len(P))
    for a, (key, w, dt) in {'siz': ('value', 1, np.float32), 'pid': ('value', 1, np.int32), 'rot': ('vector', 3, np.float32)}.items():
        A_ = BP.data.attributes[a]; buf = np.empty(bn * w, dt); A_.data.foreach_get(key, buf); me.attributes.new(a, A_.data_type, 'POINT').data.foreach_set(key, buf.reshape(bn, w)[pk].ravel())
    o = bpy.data.objects.new('ZONE_ISL_BankPlants', me); sc.collection.objects.link(o); o.modifiers.new('GN', 'NODES').node_group = next(q for q in BP.modifiers if q.type == 'NODES').node_group; print('ISL bank plants', len(P), flush=True)
    o = next((o for o in bpy.data.objects if o.name.startswith('WS05_02_Body') and abs(o.matrix_world.translation.x - .1) < 3 and abs(o.matrix_world.translation.y + 100.9) < 3), None)      # 油燈旁的掃帚讓開一點
    if o:
        while o.parent: o = o.parent
        print('ISL broom', o.name, flush=True); o.location.x -= 1.1
    # 島上和兩岸的植物：拿村裡已有的（柳、芒草、竹）複製
    def grp(pref, like):      # 同一組零件
        base = next((o for o in bpy.data.objects if o.name.startswith(pref) and like in o.name), None); return base
    def fam(o):
        c = sum((o.matrix_world @ Vector(q) for q in o.bound_box), Vector()) / 8; stem = re.split(r'_(Leaves|Plumes|Stems|Culms|Trunk|Limb)', o.name)[0]; return c, [q for q in bpy.data.objects if q.type == 'MESH' and q.name.startswith(stem) and (q.matrix_world.translation - o.matrix_world.translation).length < .05]
    import re; FAM = {}
    for key, pref, like in (('reedL', 'QP', 'Clump_Large_Stems'), ('reedM', 'QP', 'Clump_Mid_Stems'), ('reedY', 'QP', 'Clump_Young_Leaves'), ('bam', 'Bamboo_Clump', '_Culms')):
        o = grp(pref, like)
        if o:
            FAM[key] = fam(o)[1]
            if key == 'bam': nn = o.name.replace('_Culms', '_Leaves'); FAM[key] = [o] + ([bpy.data.objects[nn]] if nn in bpy.data.objects else [])
        print('ISL fam', key, [q.name for q in FAM.get(key, [])][:6], flush=True)
    wl = [o for o in bpy.data.objects if o.name.startswith('WL') and o.type == 'EMPTY' or (o.type == 'EMPTY' and 'WILLOW' in o.name.upper())]; print('ISL willow', [(o.name, len(o.children), tuple(round(v, 1) for v in o.matrix_world.translation)) for o in wl][:8], flush=True)
    def put(objs, ref, x, y, s=1., tag=''):
        rz = Matrix.Rotation(R_.uniform(0, 6.28), 4, 'Z'); T = Matrix.Translation((x, y, ground_z(x, y) - .03)) @ rz @ Matrix.Scale(s, 4) @ Matrix.Translation(-ref)
        for o in objs: c = o.copy(); c.parent = None; sc.collection.objects.link(c); c.matrix_world = T @ o.matrix_world; c.name = 'ZONE_ISL_' + tag + o.name
    def ref_of(objs): o = objs[0]; bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; return Vector((sum(b.x for b in bb) / 8, sum(b.y for b in bb) / 8, min(b.z for b in bb)))
    for key, pts in {'reedL': [(-53.5, -106.5), (-60.5, -109.5), (-58.0, -127.5), (-73.5, -133.0), (-80.5, -153.0), (-40.5, -121.0), (-75.5, -108.5)], 'reedM': [(-51.6, -108.2), (-63.0, -111.5), (-59.8, -129.5), (-71.6, -131.0), (-38.8, -122.6), (-87.5, -128.0)], 'reedY': [(-55.0, -110.0), (-66.5, -128.5), (-76.5, -146.0)], 'bam': [(-66.0, -119.5), (-71.5, -141.0)]}.items():
        if key in FAM and FAM[key]:
            rf = ref_of(FAM[key])
            for x, y in pts:
                for _ in range(400):      # 只長在水線附近和岸上
                    e = ground_z(x, y) - float(WL(np.array(float(y))))
                    if (-.12 if key != 'bam' else .5) < e < 1.6: break
                    x, y = x + R_.uniform(-.8, .8), y + R_.uniform(-.8, .8)
                put(FAM[key], rf, x + R_.uniform(-.4, .4), y + R_.uniform(-.4, .4), R_.uniform(.85, 1.15), key + '_')
    for j, (x, y) in enumerate(((-56.5, -115.5), (-68.0, -134.0))):      # 兩棵柳樹垂到水上
        if wl:
            s_ = wl[j % len(wl)]; kids = list(s_.children_recursive); e = s_.copy(); sc.collection.objects.link(e); e.name = 'ZONE_ISL_Willow%d' % j; mp = {s_: e}
            for q in sorted(kids, key=lambda q: (lambda f: f(f, q))(lambda f, q: 0 if q.parent is None else 1 + f(f, q.parent))): c = q.copy(); sc.collection.objects.link(c); c.parent = mp.get(q.parent, e); mp[q] = c
            e.location = (x, y, ground_z(x, y) - .05); e.rotation_euler.z += 2.1 + j
    print('ISL DONE', flush=True)
# ---------------- 12/17 三根燈柱拆開（藍圖：前兩盞在路兩側離路中 2.5 m，第三盞再往裡）----------------
if 'forest' in AV:
    # 12/17 使用者圈出 TR03 樟樹近看很糟（紙板大葉、粗短幹）→ 整片樹林換成掃描葉的 W1/W2/W3 三種野樹，空隙補種
    import random as _r; from mathutils import noise; FR = _r.Random(517)
    SETS = []
    for f in ('wa1', 'wb1', 'wc1'):
        with bpy.data.libraries.load('D:/chengtian/4-素材與快取/bark-sample/broadleaf_J_%s.blend' % f, link=False) as (s_, d_):
            d_.objects = [n for n in s_.objects if n.startswith(('Leaves', 'Limb', 'Twigs', 'Root'))]
        obs = [o for o in d_.objects if o is not None]; lv = [o for o in obs if o.name.startswith('Leaves')]; wd = [o for o in obs if o not in lv]
        tmp = bpy.data.collections.new('TMPW_' + f); sc.collection.children.link(tmp)
        for o in wd: tmp.objects.link(o)
        bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
        for o in wd: o.select_set(True)
        bpy.context.view_layer.objects.active = wd[0]; bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); w = bpy.context.view_layer.objects.active   # 幹枝併成一件，416 棵才不會爆物件數
        w.data.name = 'FW_%s_Wood' % f; lv[0].data.name = 'FW_%s_Leaves' % f; SETS.append((w.data, lv[0].data, w.matrix_world.copy(), lv[0].matrix_world.copy()))
        bpy.data.objects.remove(w, do_unlink=True); bpy.data.objects.remove(lv[0], do_unlink=True); bpy.data.collections.remove(tmp)
        print('FOREST set', f, len(SETS[-1][0].polygons), len(SETS[-1][1].polygons), flush=True)
    def put_w(k, x, y, z, sz, nm):
        e = bpy.data.objects.new(nm, None); sc.collection.objects.link(e); e.location = (x, y, z); e.scale = (sz,) * 3; e.rotation_euler = (0, 0, FR.uniform(0, 6.283))
        for me, mw, t in ((SETS[k][0], SETS[k][2], 'W'), (SETS[k][1], SETS[k][3], 'L')):
            c = bpy.data.objects.new(nm + '_' + t, me); sc.collection.objects.link(c); c.parent = e; c.matrix_basis = mw
    OLD = [o for o in bpy.data.objects if o.name.startswith('V_FOREST') and o.parent is None]; POS = []; dead = []
    def kind(x, y): 
        v = noise.noise(Vector((x * .03, y * .03, 4.2))) + FR.uniform(-.45, .45)      # 同種的樹會一小群一小群
        return 0 if v < -.12 else 1 if v < .22 else 2
    for i, o in enumerate(OLD):
        l = o.matrix_world.translation; near = math.hypot(l.x, l.y + 40) < 95
        put_w(kind(l.x, l.y), l.x, l.y, ground_z(l.x, l.y) - .05, FR.uniform(.85, 1.15) if near else FR.uniform(1.05, 1.4), 'FOREST_%03d' % i); POS.append((l.x, l.y)); dead += [o] + list(o.children_recursive)
    for o in dead: bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); n2 = 0
    BAM = [o.matrix_world.translation.copy() for o in bpy.data.objects if o.parent is None and o.name.startswith(('V_Bamboo', 'V_Grove'))]
    for _ in range(6000):      # 補種：只補在既有樹林旁的空隙，村子、田、東側規劃區、溪岸都不碰
        if n2 >= 260: break
        a = FR.choice(POS[:len(OLD)]); an = FR.uniform(0, 6.283); d_ = FR.uniform(8, 12); x, y = a[0] + d_ * math.cos(an), a[1] + d_ * math.sin(an)
        if math.hypot(x, y + 40) < 92 or (36 < x < 122 and -100 < y < 12) or (-8 < x < 92 and y < -90 and y > -170): continue
        if any((x - b[0]) ** 2 + (y - b[1]) ** 2 < 58 for b in POS) or any((x - b.x) ** 2 + (y - b.y) ** 2 < 16 for b in BAM): continue
        ok_ = True
        for dx, dy in ((0, 0), (3.5, 0), (-3.5, 0), (0, 3.5), (0, -3.5)):
            h, loc, nn, _, ob, _ = sc.ray_cast(dg, Vector((x + dx, y + dy, ground_z(x + dx, y + dy) + 2.2)), Vector((0, 0, -1)), distance=6)
            if not h or not ob.name.startswith('Ground'): ok_ = False; break
        if not ok_: continue
        put_w(kind(x, y), x, y, ground_z(x, y) - .05, FR.uniform(.9, 1.35), 'FOREST_X%03d' % n2); POS.append((x, y)); n2 += 1
    for g_ in list(bpy.data.meshes):
        if g_.users == 0 and g_.name.startswith('TR03'): bpy.data.meshes.remove(g_)
    print('FOREST swapped', len(OLD), 'added', n2, flush=True)
if 'foresttint' in AV:
    # 12/17 新樹太螢光綠、遠處沒有空氣感：葉色往橄欖黃綠收、每棵深淺不同；後來加進來的材質全部補接 AirFog
    AF = bpy.data.node_groups['AirFog']; nt_n = 0
    leafm = {}
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        if o.name.startswith('FOREST_') and o.name.endswith('_L'): leafm[o.data.materials[0]] = (.435, .480, .66, .80, 1.10)
        elif o.parent and o.parent.name.startswith('ZONE_MULBERRY') and o.material_slots and o.material_slots[0].material and 'Leaf' in o.material_slots[0].material.name: leafm[o.data.materials[0]] = (.450, .485, .72, .85, 1.10)
    for m, (h0, h1, sat, v0, v1) in leafm.items():
        if m.get('olive'): continue
        m['olive'] = 1; N, L = m.node_tree.nodes, m.node_tree.links; mu = next(n for n in N if n.type == 'MIX' and n.data_type == 'RGBA'); out = next(q for q in mu.outputs if q.type == 'RGBA')
        tgt = [l.to_socket for l in out.links]; hs = N.new('ShaderNodeHueSaturation'); oi = N.new('ShaderNodeObjectInfo'); hs.inputs['Saturation'].default_value = sat
        for nm, a, b, k in (('Hue', h0, h1, 1), ('Value', v0, v1, 7.31)):
            fr = N.new('ShaderNodeMath'); fr.operation = 'MULTIPLY'; fr.inputs[1].default_value = k; L.new(oi.outputs['Random'], fr.inputs[0]); f2 = N.new('ShaderNodeMath'); f2.operation = 'FRACT'; L.new(fr.outputs[0], f2.inputs[0])
            mp = N.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = a; mp.inputs['To Max'].default_value = b; L.new(f2.outputs[0], mp.inputs['Value']); L.new(mp.outputs[0], hs.inputs[nm])
        L.new(out, hs.inputs['Color'])
        for t in tgt: L.new(hs.outputs['Color'], t)
        for n in N:
            if n.type == 'HUE_SAT' and n is not hs: n.inputs['Value'].default_value = 1.45; n.inputs['Saturation'].default_value = 1.05
    used = {sl.material for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith('FOREST_') or (o.parent and o.parent.name.startswith('ZONE_MULBERRY'))) for sl in o.material_slots if sl.material}   # 全部材質都加會爆顯存，只加樹
    for m in used:
        if not m.node_tree or m.get('air') or m.name.startswith(('Smoke', 'SM01', 'Haze')) or any(n.type in ('VOLUME_PRINCIPLED', 'PRINCIPLED_VOLUME') for n in m.node_tree.nodes): continue
        ot = next((q for q in m.node_tree.nodes if q.type == 'OUTPUT_MATERIAL' and q.is_active_output), None)
        if not ot or not ot.inputs['Surface'].is_linked: continue
        m['air'] = 1; tgt = ot.inputs['Surface']; mxn = tgt.links[0].from_node
        if mxn.type == 'MIX_SHADER' and mxn.inputs[1].is_linked and mxn.inputs[1].links[0].from_node.type == 'BSDF_TRANSPARENT': tgt = mxn.inputs[2]      # 葉片卡：只霧化葉子，透明處不能加，不然疊成藍色
        s_ = tgt.links[0].from_socket; q = m.node_tree.nodes.new('ShaderNodeGroup'); q.node_tree = AF; m.node_tree.links.new(s_, q.inputs[0]); m.node_tree.links.new(q.outputs[0], tgt); nt_n += 1
    print('TINT leaf mats', len(leafm), 'air added', nt_n, flush=True)
if 'lamps3' in AV:
    bpy.context.view_layer.update(); root = next(o for o in bpy.data.objects if o.name.startswith('STORY_ST03')); T_ = [(.1, -100.9), (5.55, -100.9), (2.3, -76.9)]; OLDY = (-99.2, -96.6, -94.0); nl = [0, 0, 0]
    z_old = root.matrix_world.translation.z
    for o in list(root.children):
        c = sum((o.matrix_world @ Vector(q) for q in o.bound_box), Vector()) / 8 if o.type == 'MESH' else o.matrix_world.translation; k = min(range(3), key=lambda i: abs(c.y - OLDY[i])); x, y = T_[k]
        o.matrix_world = Matrix.Translation((x - 7.0, y - OLDY[k], ground_z(x, y) - .02 - z_old)) @ o.matrix_world; nl[k] += 1
    bpy.context.view_layer.update(); print('LAMPS3', nl, root.name, flush=True)
    for k, (x, y) in enumerate(T_):      # 檢查有沒有撞到東西
        z = ground_z(x, y); hit = set()
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith(('ST03', 'Ground', 'V_Ground', 'V_Road', 'V_Hill', 'Terrain')): continue
            b = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if max(q.x for q in b) - min(q.x for q in b) < 12 and min(q.x for q in b) < x + .35 and max(q.x for q in b) > x - .35 and min(q.y for q in b) < y + .35 and max(q.y for q in b) > y - .35 and max(q.z for q in b) > z + .15 and min(q.z for q in b) < z + 2.6: hit.add(o.name)
        print('LAMP', k, (x, y), 'hits', list(hit)[:8], flush=True)
    SHOTS['LP1'] = ((2.6, -119, 1.7), (1.6, -100, 2.2), 28); SHOTS['LP2'] = ((-.4, -90, 1.7), (2.0, -76, 1.9), 30)
if 'mulberry' in AV:
    import random as _r; R_ = _r.Random(44)
    _src = open(A1 + 'annex/annex_plan.py', encoding='utf-8').read(); _g = {}
    exec(_src[:_src.index('KINDS = ')].replace('from PIL import Image, ImageDraw, ImageFont', ''), _g)
    CELLS = G16
    def pad_d(x, y): return min(max(abs(x - cx) - 7, abs(y - cy) - 7.5) for cx, cy in CELLS)
    bpy.context.view_layer.update()
    BUSY = []      # 已經放好的東西（道具、故事物件、大樹）：用世界外框擋開
    for o in sc.collection.all_objects:
        if o.type != 'MESH' or not o.name.startswith(('ZONE_', 'STORY_', 'DW_', 'GT02', 'WL', 'ZN', 'YW_', 'PV', 'TS')) or o.name.startswith('ZONE_PAD'): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0, x1 = min(b.x for b in bb), max(b.x for b in bb); y0, y1 = min(b.y for b in bb), max(b.y for b in bb)
        if x1 - x0 < 25 and y1 - y0 < 25: BUSY.append((x0, x1, y0, y1))
    print('MULB busy', len(BUSY), flush=True)
    def okpt(x, y):
        if not 2.6 < pad_d(x, y) < 8.5: return False
        if not _g['free']([(x, y), (x + 1.8, y), (x - 1.8, y), (x, y + 1.8), (x, y - 1.8)]): return False
        if any(math.hypot(x - r[0], y - r[1]) < max(r[4], r[5]) / 2 + 4.6 for r in _g['RECTS']): return False
        return not any(a - 2.3 < x < b + 2.3 and c - 2.3 < y < d + 2.3 for a, b, c, d in BUSY)
    rows = []
    for x in range(8, 98):
        for y in range(-166, -28):
            for ang in (0, math.pi / 2):
                pts = []
                for k in range(6):
                    q = (x + k * 4.3 * math.cos(ang), y + k * 4.3 * math.sin(ang))
                    if not okpt(*q): break
                    pts.append(q)
                if len(pts) >= 3: rows.append((len(pts), -abs(pad_d(*pts[0]) - 3.2), R_.random(), pts))
    rows.sort(reverse=True); pick = []
    for r in rows:
        if len(pick) >= 4: break
        if any(math.hypot(a[0] - b[0], a[1] - b[1]) < 9 for q in pick for a in q for b in r[3]): continue
        pick.append(r[3])
    print('MULB rows', len(rows), [(len(q), q[0], q[-1]) for q in pick], flush=True)
    SETS = []
    for f in ('mn3', 'mn3b'):
        with bpy.data.libraries.load('D:/chengtian/4-素材與快取/bark-sample/broadleaf_J_%s.blend' % f, link=False) as (s_, d_):
            d_.objects = [n for n in s_.objects if n.startswith(('Leaves', 'Limb', 'Twigs'))]
        SETS.append([o for o in d_.objects if o is not None])
    n = 0
    for ri, row in enumerate(pick):
        skip = {1 + ri % 2, 4} if ri != 2 else {3}      # 抽掉幾棵、位置錯開，不要像圍籬
        for qi, (x, y) in enumerate(row):
            if qi in skip: continue
            x += R_.uniform(-.8, .8); y += R_.uniform(-.8, .8)
            root = bpy.data.objects.new('ZONE_MULBERRY_%02d' % n, None); sc.collection.objects.link(root)
            for o in SETS[n % 2]:
                c = o.copy(); sc.collection.objects.link(c); c.parent = root; c.name = 'ZONE_MULB_%02d_%s' % (n, o.name)
            k_ = R_.uniform(.56, .80); root.scale = (k_, k_, k_); root.rotation_euler.z = R_.uniform(0, 6.28)
            root.location = (x, y, ground_z(x, y) - .05); n += 1
    print('MULB trees', n, flush=True)
    for ri, row in enumerate(pick):
        mx = sum(q[0] for q in row) / len(row); my = sum(q[1] for q in row) / len(row)
        dx, dy = row[-1][0] - row[0][0], row[-1][1] - row[0][1]; L_ = math.hypot(dx, dy); dx /= L_; dy /= L_
        near = min(CELLS, key=lambda c: math.hypot(c[0] - mx, c[1] - my)); nx, ny = -dy, dx
        if (near[0] - mx) * nx + (near[1] - my) * ny < 0: nx, ny = -nx, -ny     # 鏡頭站在田那一側
        e = Vector((mx - dx * 9 + nx * 9, my - dy * 9 + ny * 9, 0)); z0 = ground_z(mx, my)
        SHOTS['MB%d' % (ri + 1)] = ((e.x, e.y, max(ground_z(e.x, e.y), z0) + 2.6), (mx, my, z0 + 1.6), 30)
# ---------------- 12/17 村口木牌樓 PL01：跨在主路上，正面朝村外（南） ----------------
if 'archway' in AV:
    _src = open(A1 + 'annex/annex_plan.py', encoding='utf-8').read(); _g = {}
    exec(_src[:_src.index('KINDS = ')].replace('from PIL import Image, ImageDraw, ImageFont', ''), _g)
    RD = [Vector((q[0], q[1])) for q in _g['g']['ROAD_MAIN']]; YA = float(next((a[3:] for a in AV if a.startswith('ya=')), '-110.5'))
    print('ARCH road', [tuple(round(c, 1) for c in q) for q in RD], flush=True)
    for a, b in zip(RD, RD[1:]):
        if (a.y - YA) * (b.y - YA) <= 0 and a.y != b.y:
            t = (YA - a.y) / (b.y - a.y); c = a.lerp(b, t); d = (b - a).normalized(); break
    if d.y < 0: d = -d      # d＝進村方向
    rz = math.atan2(d.y, d.x) - math.pi / 2; side = Vector((d.y, -d.x))
    with bpy.data.libraries.load(A1 + 'pl01/PL01_Archway_v003.blend', link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if n.startswith('PL01_')]
    bpy.context.view_layer.update()
    for o in sc.collection.all_objects:      # 落點附近已經有什麼（只列出來，給人看）
        if o.type == 'MESH' and len(o.data.vertices) < 400000:
            w_ = o.matrix_world.translation
            if abs(w_.x - c.x) < 4.2 and abs(w_.y - c.y) < 3 and max(o.dimensions) < 8: print('ARCH near', o.name, tuple(round(v, 1) for v in w_), tuple(round(v, 1) for v in o.dimensions), flush=True)
    root = bpy.data.objects.new('ZONE_ARCHWAY', None); sc.collection.objects.link(root)
    for o in d_.objects:
        if o is None: continue
        sc.collection.objects.link(o); o.name = 'ZONE_' + o.name
        if o.parent is None: o.parent = root
    fz = [ground_z(c.x + side.x * u + d.x * v, c.y + side.y * u + d.y * v) for u in (-2.25, 2.25) for v in (-1.6, 0, 1.6)]
    root.location = (c.x, c.y, sorted(fz)[2] + .01); root.rotation_euler.z = rz
    print('ARCH at', round(c.x, 1), round(c.y, 1), 'ground', [round(z, 2) for z in fz], flush=True)
    z0 = sorted(fz)[2]; Q = lambda u, v, h: (c.x + side.x * u + d.x * v, c.y + side.y * u + d.y * v, z0 + h)
    SHOTS['AR1'] = (Q(.6, -13, 1.7), Q(0, 4, 2.6), 28); SHOTS['AR2'] = (Q(-9, -9, 3.2), Q(0, 0, 2.6), 30); SHOTS['AR3'] = (Q(-.8, 15, 1.8), Q(0, 0, 2.6), 30)
# ---------------- 12/17 煙囪 CH01：舊方塊煙囪（有的比屋脊還矮）全換掉、缺的補上，炊煙接到煙囪口 ----------------
if 'chimney' in AV:
    import random as _r, re as _re; R_ = _r.Random(58)
    _src = open(A1 + 'annex/annex_plan.py', encoding='utf-8').read(); _g = {}
    exec(_src[:_src.index('KINDS = ')].replace('from PIL import Image, ImageDraw, ImageFont', ''), _g)
    bpy.context.view_layer.update(); OLD = {}
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and _re.search(r'_Chim(ney|Cap)(\.\d+)?$', o.name)]:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; 
        if 'ChimCap' not in o.name: OLD[o.parent.name if o.parent else o.name] = sum(bb, Vector()) / 8
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    def roof(x, y):      # 由上往下打，跳過樹葉，只認屋頂
        z = 30.
        for _ in range(40):
            ok, p, n, _, ob, _ = sc.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)), distance=40)
            if not ok: return None
            if _re.match(r'(t\d\d|QR_)', ob.name) or _re.search('Roof|_deck|Tile|Ridge|Verge', ob.name): return p.z
            z = p.z - .02
        return None
    def slope(x, y, e=.8):      # 下坡方向
        b = None
        for k in range(24):
            a = k / 24 * 2 * math.pi; h1, h0 = roof(x + e * math.cos(a), y + e * math.sin(a)), roof(x - e * math.cos(a), y - e * math.sin(a))
            if h1 is None or h0 is None: continue
            if b is None or h0 - h1 > b[0]: b = (h0 - h1, a)
        return b
    JOB = []      # (標籤, x, y, 款)
    KOLD = {'HOUSE_廣場西南 店屋': 'b', 'HOUSE_樹後 兩層店住': 'a', 'HOUSE_廣場東 茶屋': 'a', 'HOUSE_煉丹房': 'a'}
    for k, c in OLD.items(): JOB.append((k, c.x, c.y, KOLD.get(k, 'c')))
    for hn, kd, sd in (('H05', 'b', 1), ('H14', 'b', -1), ('H16', 'b', 1), ('H10', 'a', -1), ('H19', 'b', 1), ('H25', 'b', -1), ('H26', 'c', 1)):
        x, y, fx, fy, w, d = _g['frame'](_g['HS'][int(hn[1:]) - 1]); JOB.append((hn, x - fx * d * .17 - fy * sd * w * .27, y - fy * d * .17 + fx * sd * w * .27, kd))
    with bpy.data.libraries.load(A1 + 'ch01/CH01_Chimney_v003.blend', link=False) as (s_, d_): d_.objects = [n for n in s_.objects if n.startswith(('CH01', 'MOUTH'))]
    KIT = {k: [o for o in d_.objects if o is not None and o.parent is not None and o.parent.name.startswith('CH01' + k)] for k in 'abc'}; MZ = {k: next(o.location.z for o in KIT[k] if o.name.startswith('MOUTH')) for k in 'abc'}; MTH = {}
    for j, (tag, x, y, kd) in enumerate(JOB):
        h = roof(x, y); sl = slope(x, y)
        if h is None or sl is None: print('CHIM miss', tag, round(x, 1), round(y, 1), flush=True); continue
        top = max([q for q in (roof(x + r * math.cos(a), y + r * math.sin(a)) for r in (.8, 1.6, 2.4, 3.2) for a in [i * math.pi / 6 for i in range(12)]) if q is not None and q < h + 3] + [h])      # 附近屋脊
        z = h - .06; lift = max(0, top + .45 - (z + MZ[kd])); z += min(lift, .75)      # 出煙口至少高過屋脊 0.45 m
        root = bpy.data.objects.new('ZONE_CHIMNEY_%02d_%s' % (j, tag), None); sc.collection.objects.link(root); root.location = (x, y, z); root.rotation_euler.z = sl[1] - math.pi / 2
        for o in KIT[kd]:
            if o.type != 'MESH' or ('Collar' in o.name and lift > .12): continue
            c = o.copy(); sc.collection.objects.link(c); c.parent = root; c.name = 'ZONE_CHIM_%02d_%s' % (j, o.name)
        MTH[tag] = Vector((x, y, z + MZ[kd])); print('CHIM', tag, kd, tuple(round(v, 1) for v in (x, y, z)), 'roof', round(h, 2), 'ridge', round(top, 2), 'lift', round(lift, 2), flush=True)
        q = MTH[tag]; a = sl[1] + .5; SHOTS['CM%02d' % j] = ((q.x + 6.5 * math.cos(a), q.y + 6.5 * math.sin(a), q.z + 1.2), (q.x, q.y, q.z - .5), 42)
    SM = {o.name[-3:]: o for o in bpy.data.objects if o.name.startswith('ZONE_LIFE_Smoke_H')}; print('SMOKE', list(SM), list(MTH), flush=True)
    with bpy.data.libraries.load(ZD + 'ZN18_Smoke_v005.blend', link=False) as (s_, d_): d_.meshes = [n for n in s_.meshes if n.startswith('SM01')]
    NEWS = {m.name[:5]: m for m in d_.meshes}
    for o in SM.values(): o.data = NEWS['SM01b' if 'Cooking' in o.data.name or 'SM01b' in o.data.name else 'SM01a']
    def mv(key, o):
        if key not in MTH: print('SMOKE no mouth', key, flush=True); return
        o.location = MTH[key] + Vector((0, 0, .02))
    for hn in ('H05', 'H14', 'H16'): mv(hn, SM[hn])
    mv('ANNEX_H08_A1', SM['H08'])
    for key, src in (('HOUSE_煉丹房', 'H14'), ('ANNEX_H21_A1', 'H16')):
        c = SM[src].copy(); sc.collection.objects.link(c); c.name = 'ZONE_LIFE_Smoke_' + key; s_ = R_.uniform(.8, .95); c.scale = (s_, s_, s_); mv(key, c)
    SHOTS['CS1'] = ((14, -108, 3.2), (-8, -88, 5.5), 30); SHOTS['CS2'] = ((2, -56, 1.7), (-20, -78, 4.2), 34)
# ---------------- 12/16 稻草人、驅鳥竿、驅鳥繩（Codex QC01 v002，Claude 審過）放進稻田裡 ----------------
if 'scarecrow' in AV:
    import random as _r; R_ = _r.Random(31)
    CELLS = [(22 + 15 * i, -105 - 16 * j) for i in range(3) for j in range(3)] + [(22, -153)] + [tuple(c) for c in json.load(open(A1 + 'annex/paddy_plan.json'))]
    CELLS = [c for c in CELLS if any(o.name.startswith(('V_Paddy', 'ZONE_PAD_V_Paddy')) and abs(o.matrix_world.translation.x - c[0]) < 2 and abs(o.matrix_world.translation.y - c[1]) < 2 for o in bpy.data.objects)] or CELLS
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-scarecrow/out/A1_Scarecrow_v002.blend', link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if n.endswith('_LOD0')]
    QC = {o.name[:5]: o for o in d_.objects if o is not None}
    cells = CELLS[:]; R_.shuffle(cells)
    PLAN = ['QC01a', 'QC01b', 'QC01c', 'QC01d', 'QC01e', 'QC01a', 'QC01d']
    for k, key in enumerate(PLAN):
        if k >= len(cells): break
        cx, cy = cells[k]
        if key == 'QC01e':
            x, y = cx + R_.choice((-1, 1)) * 5.6, cy + R_.uniform(-3, 3); rz = math.pi / 2
        else:
            x, y = cx + R_.uniform(-3.5, 3.5), cy + R_.uniform(-3.5, 3.5); rz = R_.uniform(-.6, .6) + math.pi * R_.choice((0, 1))
        src = QC[key]
        def _cp(sr, par=None):
            c = sr.copy(); sc.collection.objects.link(c); c.parent = par
            if par is not None: c.matrix_parent_inverse = sr.matrix_parent_inverse.copy()
            for ch in sr.children: _cp(ch, c)
            return c
        if src.name not in sc.collection.objects:
            o = src; sc.collection.objects.link(o)
            for ch in o.children_recursive:
                if ch.name not in sc.collection.objects: sc.collection.objects.link(ch)
        else: o = _cp(src)
        o.name = 'ZONE_FIELD_SC_%s_%d' % (key, k); o.location = (x, y, ground_z(x, y) - .15); o.rotation_euler = (0, 0, rz)
        print('SCARECROW', key, round(x, 1), round(y, 1), flush=True)
        if k == 0: SHOTS['SC1'] = ((x + 5, y - 6, 2.2), (x, y, 1.1), 30)
        if key == 'QC01e': SHOTS['SC2'] = ((x - 6 if x > cx else x + 6, y - 5, 2.4), (x, y, .8), 30)
    sc['SC_SHOTS'] = repr({k: v for k, v in SHOTS.items() if k.startswith('SC')})
if 'SC_SHOTS' in sc.keys():
    SHOTS.update({k: v for k, v in eval(sc['SC_SHOTS']).items() if k not in SHOTS})
if 'hidesc' in AV:
    for o in bpy.data.objects:
        if o.name.startswith('ZONE_FIELD_SC_'):
            for ch in [o] + list(o.children_recursive): ch.hide_render = True
# ---------------- 12/16 村東、村南新開的田邊原本沒有地被草（V_GroundCover 只鋪到 x<48、y>-112）：照同一套草叢補一層 ----------------
if 'grassE' in AV:
  for SRCN, NPER in (('V_GroundCover', 30), ('V_Ground2', 30)):
      import random as _r; R_ = _r.Random(23)
      _src = open(A1 + 'annex/annex_plan.py', encoding='utf-8').read(); _g = {}
      exec(_src[:_src.index('KINDS = ')].replace('from PIL import Image, ImageDraw, ImageFont', ''), _g)
      GC = bpy.data.objects[SRCN]; Mg = GC.matrix_world; gv = GC.data.vertices
      old = [(Mg @ v.co) for v in gv]
      from collections import defaultdict
      occ = defaultdict(int)
      for w in old: occ[(int(w.x // 2), int(w.y // 2))] += 1
      PADS = []
      for o in bpy.data.objects:
          if o.type == 'MESH' and o.name.startswith(('V_Paddy', 'ZONE_PAD_V_Paddy')):
              b = [o.matrix_world @ Vector(c) for c in o.bound_box]
              PADS.append((min(v.x for v in b) - .5, max(v.x for v in b) + .5, min(v.y for v in b) - .5, max(v.y for v in b) + .5))
      BOX = []
      for o in bpy.data.objects:
          top = o
          while top.parent: top = top.parent
          if o.type == 'MESH' and top.name.startswith(('ANNEX_', 'ZONE_FIELD_', 'ZONE_WALL_', 'ZONE_PERSIM', 'ZN', 'ZONE_Z')) and o.dimensions.length < 40:
              b = [o.matrix_world @ Vector(c) for c in o.bound_box]
              BOX.append((min(v.x for v in b) - .4, max(v.x for v in b) + .4, min(v.y for v in b) - .4, max(v.y for v in b) + .4))
      def blocked(x, y):
          if occ.get((int(x // 2), int(y // 2)), 0) > 2: return True
          for a, b_, c, d in PADS:
              if a < x < b_ and c < y < d: return True
          for a, b_, c, d in BOX:
              if a < x < b_ and c < y < d: return True
          return not _g['free']([(x, y)])
      attrs = [a.name for a in GC.data.attributes if a.domain == 'POINT' and a.name != 'position' and not a.name.startswith('.')]
      src_vals = {a: [None] * len(gv) for a in attrs}
      KEY = {'FLOAT_VECTOR': ('vector', 3), 'FLOAT_COLOR': ('color', 4), 'BYTE_COLOR': ('color', 4), 'QUATERNION': ('value', 4), 'FLOAT2': ('vector', 2), 'FLOAT': ('value', 1), 'INT': ('value', 1), 'BOOLEAN': ('value', 1)}
      attrs = [a for a in attrs if GC.data.attributes[a].data_type in KEY]
      for a in attrs:
          at = GC.data.attributes[a]; key, n = KEY[at.data_type]
          buf = [0] * (len(gv) * n) if at.data_type in ('INT', 'BOOLEAN') else [0.0] * (len(gv) * n)
          if at.data_type == 'BOOLEAN': buf = [False] * len(gv)
          at.data.foreach_get(key, buf); src_vals[a] = (n, buf, at.data_type, key)
      pts = []; pick = []
      for x0 in range(-30, 104, 2):
          for y0 in range(-170, -24, 2):
              if occ.get((x0 // 2, y0 // 2), 0) > 2: continue
              for k in range(NPER):
                  x, y = x0 + R_.random() * 2, y0 + R_.random() * 2
                  if blocked(x, y): continue
                  z = ground_z(x, y)
                  if z is None or z < -50: continue
                  pts.append((x, y, z)); pick.append(R_.randrange(len(gv)))
      me = bpy.data.meshes.new(SRCN + '_E'); me.vertices.add(len(pts))
      me.vertices.foreach_set('co', [c for p_ in pts for c in p_])
      for a in attrs:
          n, buf, dt, key = src_vals[a]; at = me.attributes.new(a, dt, 'POINT')
          nb = []
          for i in pick: nb.extend(buf[i * n:(i + 1) * n])
          at.data.foreach_set(key, nb)
      ob = bpy.data.objects.new(SRCN + '_E', me); sc.collection.objects.link(ob)
      m = ob.modifiers.new('GN', 'NODES'); m.node_group = GC.modifiers['GN'].node_group
      print('GRASS_E', SRCN, len(pts), attrs, flush=True)
# ---------------- 每戶院子（12/15：村子太空像公園 → 民居圍出院子、踩實泥地、竹籬，留院門）----------------
if 'yards' in AV:
    from mathutils import Matrix, noise
    sys.path.insert(0, 'D:/chengtian/4-素材與快取/bark-sample')
    import importlib.util
    _src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
    _ns = {}; exec(_src[_src.index('CREEK = '):_src.index('FOOTPATHS')], _ns)
    _fp = _src[_src.index('FOOTPATHS = '):]; exec(_fp[:_fp.index('\n')], _ns)
    HS = _ns['HOUSES']
    def seg_d(px, py, a, b):
        ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-9
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2)); return math.hypot(px - ax - t * dx, py - ay - t * dy)
    def poly_d(px, py, P): return min(seg_d(px, py, P[i], P[i + 1]) for i in range(len(P) - 1))
    WAYS = [(_ns['ROAD_MAIN'], 3.4), (_ns['LANE_HOME'], 2.4), (_ns['PATH_WEST'], 2.0), (_ns['PATH_EAST'], 1.8), (_ns['PATH_NORTH'], 1.8),
            (_ns['PATH_HERB'], 1.6), (_ns['CREEK'], 5.0), (_ns['CHANNEL'], 2.0)] + [(f, 1.2) for f in _ns['FOOTPATHS']]
    def hfoot(h, grow):
        x, y, w, d, _, fc, _n = h; fx, fy = fc[0] - x, fc[1] - y; L_ = math.hypot(fx, fy) or 1; fx, fy = fx / L_, fy / L_
        return x, y, fx, fy, w / 2 + grow, d / 2 + grow
    def in_house(px, py, grow=.6, skip=None):
        for i, h in enumerate(HS):
            if i == skip: continue
            x, y, fx, fy, hw, hd = hfoot(h, grow); u = (px - x) * fx + (py - y) * fy; v = -(px - x) * fy + (py - y) * fx
            if abs(u) < hd and abs(v) < hw: return True
        return False
    ZONES_BLOCK = [(30, -89.5, 11, 7), (53, -56.5, 9, 13), (-64, -49, 12.5, 7), (-37.5, -62, 9, 6), (-20, -56, 10, 7), (-21, -78, 6, 6), (52, 0, 14, 14)]
    def blocked(px, py, own):
        if math.hypot(px - _ns['PLAZA_C'][0], py - _ns['PLAZA_C'][1]) < _ns['PLAZA_R'] + 1.5: return True
        for P, r in WAYS:
            if poly_d(px, py, P) < r: return True
        for cx, cy, hw, hd in ZONES_BLOCK:
            if abs(px - cx) < hw and abs(py - cy) < hd: return True
        return in_house(px, py, .6, own)
    # 民居才圍院子：廣場店屋 H01–H07 不圍；H11、H13 已是 Z2 後院
    PICK = {7: 'QP04a', 8: 'QP04c', 9: 'QP04a', 11: 'QP04c', 13: 'QP04a', 14: 'QP04c', 15: 'QP04a', 16: 'QP04c', 17: 'QP04a',
            18: 'QP04c', 19: 'QP04a', 20: 'QP04c', 21: 'QP04a', 22: 'QP04c', 23: 'QP04a', 24: 'QP04c', 25: 'QP04a'}
    IGN = ('Ground', 'V_Ground', 'V_CreekBed', 'Terrain', 'ZONE_', 'GREEN', 'UG', 'V_Foam', 'V_Water', 'V_Creek')
    # 障礙物：院子附近、離地 0.3 m 以上的小物件（晾衣架、柴堆、樹幹、缸…）的平面外框
    OBS = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith(IGN) or o.name[:3] in {f'H{k:02d}' for k in range(1, 27)}: continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        x0_, x1_ = min(v.x for v in bb), max(v.x for v in bb); y0_, y1_ = min(v.y for v in bb), max(v.y for v in bb); z1_ = max(v.z for v in bb)
        if (x1_ - x0_) > 12 or (y1_ - y0_) > 12 or z1_ - min(v.z for v in bb) < .3: continue
        OBS.append((x0_ - .1, x1_ + .1, y0_ - .1, y1_ + .1))
    print('OBS', len(OBS), flush=True)
    def hits(pa, pb):
        for k in range(9):
            t = k / 8; px, py = pa.x + (pb.x - pa.x) * t, pa.y + (pb.y - pa.y) * t
            for (a0, a1, b0, b1) in OBS:
                if a0 < px < a1 and b0 < py < b1: return True
        return False
    rr = random.Random(1215); MYD = mat_yard((1.35, 1.18, .95), .8); MYD.name = 'ZN05_YardDirt'
    ycount = 0
    for i, kind in PICK.items():
        x, y, fx, fy, hw, hd = hfoot(HS[i], 0)
        FR, BK, SD = 2.2 + rr.random(), 3.5 + 2 * rr.random(), 2.0 + 1.5 * rr.random()
        def W(u, v): return (x + u * fx - v * fy, y + u * fy + v * fx)
        u0, u1, v0, v1 = -hd - BK, hd + FR, -hw - SD, hw + SD
        corners = [W(u1, v0), W(u0, v0), W(u0, v1), W(u1, v1)]
        # 地面：院子範圍內、不在路/溪/別戶上
        xs = [c[0] for c in corners]; ys = [c[1] for c in corners]; step = .3
        vs, fs, idx = [], [], {}
        nx, ny = int((max(xs) - min(xs)) / step) + 2, int((max(ys) - min(ys)) / step) + 2
        def okp(px, py):
            u = (px - x) * fx + (py - y) * fy; v = -(px - x) * fy + (py - y) * fx; j = .5 * noise.noise(Vector((px * .5, py * .5, i)))
            return (u0 + .3 + j < u < hd - .2) and (v0 + .3 + j < v < v1 - .3 - j) and not blocked(px, py, i)
        for jy in range(ny + 1):
            for ix in range(nx + 1):
                px, py = min(xs) + ix * step, min(ys) + jy * step
                if okp(px, py): idx[(ix, jy)] = len(vs); vs.append((px, py, ground_z(px, py) + .025))
        for jy in range(ny):
            for ix in range(nx):
                q = [(ix, jy), (ix + 1, jy), (ix + 1, jy + 1), (ix, jy + 1)]
                if all(k in idx for k in q): fs.append(tuple(idx[k] for k in q))
        if len(fs) < 20: print('YARD SKIP', i + 1); continue
        me = bpy.data.meshes.new(f'ZONE_Yard_H{i + 1:02d}'); me.from_pydata(vs, [], fs); me.update(); me.materials.append(MYD)
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob); ycount += 1
        # 院子裡的草皮挖掉
        for nm in ('V_Ground2', 'V_GroundCover'):
            g2 = bpy.data.objects.get(nm)
            if not g2: continue
            bm = bmesh.new(); bm.from_mesh(g2.data); M = g2.matrix_world
            X0_, X1_, Y0_, Y1_ = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1; kill = []
            for vv in bm.verts:
                w = M @ vv.co
                if not (X0_ < w.x < X1_ and Y0_ < w.y < Y1_): continue      # 先用院子外框篩掉，不然每戶都要掃整村的草
                if okp(w.x, w.y) and okp(w.x + .6, w.y) and okp(w.x - .6, w.y - .6): kill.append(vv)
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(g2.data); bm.free()
        # 竹籬：沿四邊每 2 m 一段，前面正中留院門，碰到路、溪、別戶就斷開
        st = [f'{kind}_Straight_{c}' for c in ('A', 'B', 'C') if os.path.exists(FENCE + f'{kind}_Straight_{c}.glb')]
        ring = corners + [corners[0]]
        for k in range(4):
            (ax, ay), (bx, by) = ring[k], ring[k + 1]; L_ = math.hypot(bx - ax, by - ay); n = max(1, round(L_ / 2)); sx = L_ / (2 * n); rz = math.atan2(by - ay, bx - ax)
            for m_ in range(n):
                t = (m_ + .5) / n; px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                if k == 3 and abs(t - .5) < .65 / n + .05: continue          # 前面院門
                if blocked(px, py, i) or blocked(ax + (bx - ax) * (m_ / n), ay + (by - ay) * (m_ / n), i) or blocked(ax + (bx - ax) * ((m_ + 1) / n), ay + (by - ay) * ((m_ + 1) / n), i): continue
                pa = Vector((ax + (bx - ax) * (m_ / n), ay + (by - ay) * (m_ / n), 0)); pb = Vector((ax + (bx - ax) * ((m_ + 1) / n), ay + (by - ay) * ((m_ + 1) / n), 0))
                if hits(pa, pb): continue
                put(rr.choice(st), px, py, rz, sx, tag=f'ZONE_YardFence_H{i + 1:02d}')
    print('YARDS', ycount, flush=True)
# ---------------- 12/15 田埂：原本是沒紋理的平滑圓管，日光下發白像水泥 → 換掃描泥土，偏濕偏深；田裡泥面一起換 ----------------
if 'ridges' in AV:
    MR = mat_yard((.62, .52, .38), .5); MR.name = 'ZN06_RidgeMud'
    MP = mat_yard((.42, .36, .27), .35); MP.name = 'ZN06_PaddyMud'
    nr = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        if o.name.startswith(('V_RiceRidge', 'V_RiceRidgeCorner')):
            for sl in o.material_slots: sl.material = MR
            nr += 1
        elif o.name.startswith('V_Paddy') and not o.name.startswith('V_PaddyWater'):
            for sl in o.material_slots: sl.material = MP
    print('RIDGES', nr, flush=True)
SHOTS.update({'OV1': ((10, -175, 70), (0, -40, 0), 24),             # 南邊高空看整村
              'OV2': ((110, -40, 45), (-5, -45, 0), 24),             # 東邊高處
              'OV3': ((4, -60, 1.7), (2, -10, 3), 24),               # 主路人眼往廣場
              'OV4': ((-20, 60, 30), (5, -40, 0), 24),               # 北邊往南
              'OV5': ((30, -120, 1.7), (15, -80, 2), 24),
              'R1': ((30, -120, 1.7), (15, -80, 2), 24),             # 田埂近看（同 OV5）
              'Y1': ((22, -27, 1.7), (30, -42, 1), 24),              # 民居巷看 H08、H09 院子
              'Y2': ((2.5, -30, 1.7), (-8, -44, 1), 24),             # 主路看路西兩戶
              'Y3': ((40, -10, 22), (20, -45, 0), 26)})              # 東北高處看民居區           # 村口稻田邊往村裡
# ---------------- 溪岸芒草（12/16：QP02 四種叢沿兩岸成群，不排成一列；避開房子、路、橋頭和各區）----------------
def dup_tree(src, parent=None):
    c = src.copy(); sc.collection.objects.link(c); c.parent = parent
    if parent is not None: c.matrix_parent_inverse = src.matrix_parent_inverse.copy()
    for ch in src.children: dup_tree(ch, c)
    return c
if 'misc' in AV:
    import random
    _src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
    _ns = {}; exec(_src[_src.index('CREEK = '):_src.index('FOOTPATHS')], _ns)
    _fp = _src[_src.index('FOOTPATHS = '):]; exec(_fp[:_fp.index('\n')], _ns)
    def _sd(px, py, a, b):
        ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-9
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2)); return math.hypot(px - ax - t * dx, py - ay - t * dy)
    def _pl(px, py, P): return min(_sd(px, py, P[i], P[i + 1]) for i in range(len(P) - 1))
    WAYS_M = [(_ns['ROAD_MAIN'], 4.5), (_ns['LANE_HOME'], 3.2), (_ns['PATH_WEST'], 3.0), (_ns['PATH_EAST'], 2.6), (_ns['PATH_NORTH'], 2.6),
              (_ns['PATH_HERB'], 2.4), (_ns['CHANNEL'], 2.6)] + [(f, 2.0) for f in _ns['FOOTPATHS']]
    def near_house(px, py, g=2.0):
        for h in _ns['HOUSES']:
            x, y, w, d, _, fc, _n = h; fx, fy = fc[0] - x, fc[1] - y; L_ = math.hypot(fx, fy) or 1; fx, fy = fx / L_, fy / L_
            u = (px - x) * fx + (py - y) * fy; v = -(px - x) * fy + (py - y) * fx
            if abs(u) < d / 2 + g and abs(v) < w / 2 + g: return True
        return False
    BOX_M = [(-64, -49, 13.5, 8), (-37.5, -62, 10, 7), (-20, -56, 11, 8), (-21, -78, 7, 7), (-20, -115.5, 7, 5.5), (-9.5, -131.5, 4, 4)]
    BIG = []                                              # 大樹、竹叢、橋：芒草不塞進去
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        n = o.name
        if not ((n.startswith('Bamboo_Clump') and '_Culms' in n) or 'Trunk' in n or 'Bridge' in n or n.startswith(('V_Slab', 'ST0'))): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb)) > 14: continue
        BIG.append((min(v.x for v in bb) - .3, max(v.x for v in bb) + .3, min(v.y for v in bb) - .3, max(v.y for v in bb) + .3))
    def ok(px, py):
        if near_house(px, py) or any(_pl(px, py, P) < r for P, r in WAYS_M): return False
        if any(abs(px - cx) < hw and abs(py - cy) < hd for cx, cy, hw, hd in BOX_M): return False
        if math.hypot(px - _ns['PLAZA_C'][0], py - _ns['PLAZA_C'][1]) < _ns['PLAZA_R'] + 3: return False
        return not any(a0 < px < a1 and b0 < py < b1 for a0, a1, b0, b1 in BIG)
    with bpy.data.libraries.load(ZD + 'ZN09_Miscanthus_v002.blend', link=False) as (s_, d_): d_.objects = list(s_.objects)
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o)
    LOADED = [o.name for o in d_.objects if o is not None]
    KINDS = [('QP02a_Clump_Large', .34), ('QP02b_Clump_Mid', .36), ('QP02c_Clump_Young', .16), ('QP02d_Clump_Winter', .14)]
    SRC = {k: bpy.data.objects[k] for k, _ in KINDS}
    def pick(r_):
        u = r_.random()
        for k, w in KINDS:
            u -= w
            if u <= 0: return k
        return KINDS[-1][0]
    from collections import Counter
    REJ = Counter()
    def why(px, py):
        if near_house(px, py): return 'house'
        if any(_pl(px, py, P) < r for P, r in WAYS_M): return 'way'
        if any(abs(px - cx) < hw and abs(py - cy) < hd for cx, cy, hw, hd in BOX_M): return 'zone'
        if math.hypot(px - _ns['PLAZA_C'][0], py - _ns['PLAZA_C'][1]) < _ns['PLAZA_R'] + 3: return 'plaza'
        return 'big'
    PTS = []
    rm = random.Random(1216); C = _ns['CREEK']; nplaced = 0; ncl = 0
    for i in range(len(C) - 1):
        a, b = Vector(C[i]), Vector(C[i + 1]); L = (b - a).length; dv = (b - a) / L; nv = Vector((-dv.y, dv.x))
        s_ = rm.uniform(0, 4)
        while s_ < L:
            base = a + dv * s_
            if -140 < base.y < 60:
                for side in (-1, 1):
                    if rm.random() < .22: continue                         # 兩岸各自斷斷續續
                    cen = base + nv * side * rm.uniform(5.9, 7.6); n_ = rm.choice((2, 3, 3, 4, 5)); got = 0
                    for k in range(n_):
                        p = cen + dv * rm.uniform(-1.8, 1.8) + nv * side * rm.uniform(-.5, 1.2)
                        if _pl(p.x, p.y, C) < 5.6: REJ['creek'] += 1; continue
                        if not ok(p.x, p.y): REJ[why(p.x, p.y)] += 1; continue
                        zo = ground_z(p.x + nv.x * side * 3, p.y + nv.y * side * 3)
                        if ground_z(p.x, p.y) < zo - .35: REJ['bed'] += 1; continue          # 還在溪床斜坡上（南邊溪面寬）
                        PTS.append((p.x, p.y))
                        kind = pick(rm); r = dup_tree(SRC[kind]); r.name = 'ZONE_MISC_%03d_%s' % (nplaced, kind.split('_', 1)[1])
                        r.location = (p.x, p.y, ground_z(p.x, p.y) - .04); r.rotation_euler = (rm.uniform(-.05, .05), rm.uniform(-.05, .05), rm.uniform(0, 6.283))
                        sc_ = rm.uniform(1.25, 1.7); r.scale = (sc_, sc_, sc_ * rm.uniform(.92, 1.1)); nplaced += 1; got += 1
                    ncl += got > 0
            s_ += rm.uniform(6, 11)
    import bmesh as _bm
    for nm_ in ('V_Ground2', 'V_GroundCover'):             # 芒草叢底下的草拿掉，不然叢被草淹掉只剩穗
        o = bpy.data.objects.get(nm_)
        if not o: continue
        bm = _bm.new(); bm.from_mesh(o.data); M = o.matrix_world
        _bm.ops.delete(bm, geom=[v for v in bm.verts if any((M @ v.co - Vector((x, y, 0))).to_2d().length < 1.1 for x, y in PTS)], context='VERTS')
        bm.to_mesh(o.data); bm.free()
    for nm in LOADED:                                      # 原始四叢和檔案裡其他東西（燈、地板）移走，只留複製出來的
        o = bpy.data.objects.get(nm)
        if o is not None: bpy.data.objects.remove(o, do_unlink=True)
    print('MISC PLACED', nplaced, 'clusters', ncl, dict(REJ), len(BIG), flush=True)
SHOTS.update({'MS1': ((-47.5, -63, 1.7), (-43, -32, .4), 26),        # 西岸往上游看
              'MS2': ((-27, -72, 9), (-44, -36, 0), 24),             # 東岸高處
              'MS3': ((-36.5, -8, 1.8), (-45, -38, .2), 28),
              'MS4': ((-35.5, -11, 1.7), (-41.5, 1, .8), 28),         # 東岸看橋北那叢
              'MS5': ((-31.5, -30, 1.8), (-38, -20, .8), 28),
              'MS6': ((-27, -131, 7), (-38, -116, 0), 26)})        # 橋頭往下游看
# ---------------- 藥田換成我們的藥草（12/16：QP03 六種，一畦一種為主、畦尾混一點別種；原本 Poly Haven 散佈關掉）----------------
if 'herb' in AV:
    import random
    beds = sorted([o for o in bpy.data.objects if o.name.startswith('V_HerbBedTop')], key=lambda o: o.location.y)
    with bpy.data.libraries.load(ZD + 'ZN11_HerbBed_v002.blend', link=False) as (s_, d_): d_.objects = list(s_.objects)
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o)
    LOADED = [o.name for o in d_.objects if o is not None]
    KH = ['QP03a_PurpleSpike', 'QP03b_WhiteDense', 'QP03c_Yellow', 'QP03d_Pink', 'QP03e_RedBerry', 'QP03f_YoungGreen']
    SRCH = {k: bpy.data.objects[k] for k in KH}
    ORDER = ['QP03a_PurpleSpike', 'QP03f_YoungGreen', 'QP03b_WhiteDense', 'QP03e_RedBerry', 'QP03c_Yellow', 'QP03d_Pink', 'QP03a_PurpleSpike']
    rh = random.Random(1217); nh = 0
    for bi, bt in enumerate(beds):
        for md in list(bt.modifiers): bt.modifiers.remove(md)          # 舊的掃描花草散佈拿掉
        bb = [bt.matrix_world @ Vector(c) for c in bt.bound_box]
        x0, x1 = min(v.x for v in bb), max(v.x for v in bb); yc = sum(v.y for v in bb) / 8; zt = max(v.z for v in bb)
        main = ORDER[bi % len(ORDER)]; x = x0 + .35
        while x < x1 - .3:
            if rh.random() < .07: x += rh.uniform(.5, .9); continue    # 偶爾空一格（剛採收／沒長）
            kind = main if rh.random() < .86 else rh.choice(KH)
            r = dup_tree(SRCH[kind]); r.name = 'ZONE_HERB_%03d_%s' % (nh, kind.split('_')[1])
            sc_ = rh.uniform(.85, 1.05); r.scale = (sc_, sc_, sc_ * rh.uniform(.9, 1.15))
            r.location = (x, yc + rh.uniform(-.09, .09), zt - .01); r.rotation_euler.z = rh.uniform(0, 6.283)
            nh += 1; x += rh.uniform(.42, .56)
    for nm in LOADED:
        o = bpy.data.objects.get(nm)
        if o is not None: bpy.data.objects.remove(o, do_unlink=True)
    print('HERB PLACED', nh, len(beds), flush=True)
SHOTS.update({'HB1': ((-5, -62, 1.8), (-20, -55, .3), 26),          # 從大路看藥田
              'HB2': ((-31, -47, 2.6), (-18, -55, 0), 28),           # 從西北角看
              'HB3': ((-12.5, -48.8, 1.3), (-18, -53, .2), 32)})     # 近看畦
# ---------------- 12/16 生活感：爬牆藤（QB02 a/c/d）爬上幾戶的牆、炊煙從幾戶屋頂冒出來 ----------------
if 'life' in AV:
    import random
    _src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
    _ns = {}; exec(_src[_src.index('HOUSES = ['):_src.index(']', _src.index('HOUSES = [') + 3000) + 1], _ns) if False else None
    _hs = _src[_src.index('HOUSES = ['):]; _hs = _hs[:_hs.index('\n]') + 2]; exec(_hs, _ns); HOUSES = _ns['HOUSES']
    rl = random.Random(1216); dg = bpy.context.evaluated_depsgraph_get()
    def hit_wall(hi, d, z, lat=0.):
        x, y, w, dd, fl, face, nm = HOUSES[hi]; c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); pp = Vector((-f.y, f.x, 0))
        o = c + d * (max(w, dd) * .5 + 2.5) + pp * lat; o.z = ground_z(o.x, o.y) + z
        tgt = c + pp * lat; tgt.z = o.z
        for zz in (z, z - .4, z + .5):
            o.z = ground_z(o.x, o.y) + zz
            ok, loc, nrm, _, ob, _ = sc.ray_cast(dg, o, Vector(((tgt - o).x, (tgt - o).y, 0)).normalized(), distance=30)
            if not ok or ob is None or abs(nrm.z) > .3: continue
            if not (ob.name[:1] == 'H' and ob.name[1:3].isdigit()) or (loc.xy - c.xy).length > max(w, dd) * .85: print('LIFE hit', hi + 1, ob.name, round((loc.xy - c.xy).length, 1), flush=True); continue
            n = Vector((nrm.x, nrm.y, 0)).normalized(); return Vector((loc.x, loc.y, loc.z)), n
        return None
    def face_dirs(hi):
        x, y, w, dd, fl, face, nm = HOUSES[hi]; c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); return f, Vector((-f.y, f.x, 0))
    PLAN = []      # (種類, 房子 index, 方向, 側移, 鏡射)
    for hi, side, lat in ((2, 1, .8), (4, -1, 0), (12, 1, -.5), (13, -1, .6)): PLAN.append(('QB02a_WallVine_A', hi, 'side', side, lat))
    for hi, lat in ((7, 1.8), (10, -1.6), (14, 2.0)): PLAN.append(('QB02c_EaveVine_A', hi, 'front', 1, lat))
    for hi, lat in ((5, -2.2), (15, 2.0)): PLAN.append(('QB02d_FlowerVine_A', hi, 'front', 1, lat))
    PLACED = []
    for kind, hi, mode, side, lat in PLAN:
        f, pp = face_dirs(hi); d = f if mode == 'front' else pp * side
        h = hit_wall(hi, d, 1.4, lat)
        if h is None: print('LIFE miss', kind, hi + 1, flush=True); continue
        loc, n = h; z0 = ground_z(loc.x, loc.y)
        if kind.startswith('QB02c'):                                                    # 簷下：從牆面往上打，找屋簷底
            ok, l2, _, _, ob2, _ = sc.ray_cast(dg, loc + n * .12 + Vector((0, 0, .1)), Vector((0, 0, 1)), distance=8)
            if not ok: print('LIFE no eave', hi + 1, flush=True); continue
            z0 = l2.z - .04
        PLACED.append((kind, hi, Vector((loc.x, loc.y, z0)) + n * .01, math.atan2(n.x, -n.y), n))
    if 'before' not in AV:
        with bpy.data.libraries.load(ZD + 'ZN19_Vines_v005.blend', link=False) as (s_, d_): d_.objects = list(s_.objects)
        for o in d_.objects:
            if o is not None: sc.collection.objects.link(o)
        LOADED = [o.name for o in d_.objects if o is not None]
        for i, (kind, hi, p, rz, n) in enumerate(PLACED):
            r = dup_tree(bpy.data.objects[kind]); r.name = 'ZONE_LIFE_%02d_%s_H%02d' % (i, kind.split('_')[0], hi + 1)
            s_ = rl.uniform(.85, 1.08); r.scale = (s_ * (-1 if rl.random() < .5 else 1), 1, s_)
            r.location = p; r.rotation_euler = (0, 0, rz)
        for nm in LOADED:
            o = bpy.data.objects.get(nm)
            if o is not None: bpy.data.objects.remove(o, do_unlink=True)
        with bpy.data.libraries.load(ZD + 'ZN18_Smoke_v003.blend', link=False) as (s_, d_): d_.objects = list(s_.objects)
        for o in d_.objects:
            if o is not None: sc.collection.objects.link(o)
        for j, (hi, kind) in enumerate(((4, 'SM01b_SmokeCooking'), (7, 'SM01a_SmokeThin'), (13, 'SM01b_SmokeCooking'), (15, 'SM01a_SmokeThin'))):
            x, y = HOUSES[hi][0], HOUSES[hi][1]; f, pp = face_dirs(hi)
            q = Vector((x, y, 40)) - f * 1.2 + pp * 1.5
            ok, l3, _, _, ob3, _ = sc.ray_cast(dg, q, Vector((0, 0, -1)), distance=60)
            if not ok: continue
            src = bpy.data.objects[kind]; c = src.copy(); c.data = src.data; sc.collection.objects.link(c); c.name = 'ZONE_LIFE_Smoke_H%02d' % (hi + 1)
            c.location = (l3.x, l3.y, l3.z + .1); c.rotation_euler.z = math.radians(-60)           # 風往同一個方向吹（東北）
            s_ = rl.uniform(.9, 1.15); c.scale = (s_, s_, s_)
        for kind in ('SM01a_SmokeThin', 'SM01b_SmokeCooking'):
            o = bpy.data.objects.get(kind)
            if o is not None: bpy.data.objects.remove(o, do_unlink=True)
    for i, (kind, hi, p, rz, n) in enumerate(PLACED):
        if True:
            cp = p + n * 7 + Vector((0, 0, 1.6)); cp.z = ground_z(cp.x, cp.y) + 1.7
            SHOTS['LV%d' % i] = (tuple(cp), tuple(p + Vector((0, 0, 1.4 if not kind.startswith('QB02c') else -.5))), 28)
    print('LIFE PLACED', len(PLACED), [(k[:5], h + 1) for k, h, _, _, _ in PLACED], flush=True)
SHOTS.update({'LS1': ((10, -70, 26), (2, 0, 4), 24)})                 # 南邊高處看村子屋頂的炊煙
# ---------------- 12/16 生活道具（Codex 做、Claude 審過 v003）：晾衣竿在屋旁、燈籠和乾貨掛在簷下 ----------------
if 'props' in AV:
    import random
    _src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
    _ns = {}; _hs = _src[_src.index('HOUSES = ['):]; _hs = _hs[:_hs.index('\n]') + 2]; exec(_hs, _ns); HOUSES = _ns['HOUSES']
    rp = random.Random(1218); dg = bpy.context.evaluated_depsgraph_get()
    def _fd(hi):
        x, y, w, dd, fl, face, nm = HOUSES[hi]; c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); return c, f, Vector((-f.y, f.x, 0)), w, dd
    def _wall(hi, d, z, lat):
        c, f, pp, w, dd = _fd(hi)
        o = c + d * (max(w, dd) * .5 + 2.5) + pp * lat; tgt = c + pp * lat
        for zz in (z, z - .4, z + .5):
            o.z = ground_z(o.x, o.y) + zz
            ok, loc, nrm, _, ob, _ = sc.ray_cast(dg, o, Vector(((tgt - o).x, (tgt - o).y, 0)).normalized(), distance=30)
            if ok and ob is not None and abs(nrm.z) < .3 and ob.name[:1] == 'H' and ob.name[1:3].isdigit() and (loc.xy - c.xy).length < max(w, dd) * .85:
                return loc, Vector((nrm.x, nrm.y, 0)).normalized()
        return None
    def _eave(loc, n, out=.45):
        ok, l2, _, _, _, _ = sc.ray_cast(dg, loc + n * out + Vector((0, 0, .2)), Vector((0, 0, 1)), distance=6)
        return l2.z if ok else None
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-life/out/A1_LifeProps_v003.blend', link=False) as (s_, d_): d_.objects = list(s_.objects)
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o)
    LOADED = [o.name for o in d_.objects if o is not None]
    def _put(kind, p, rz, tag):
        r = dup_tree(bpy.data.objects[kind]); r.name = 'ZONE_PROP_%s_%s' % (tag, kind.split('_')[0])
        for ch in list(r.children_recursive):
            if 'LOD1' in ch.name: bpy.data.objects.remove(ch, do_unlink=True)
        r.location = p; r.rotation_euler = (0, 0, rz); return r
    n_ = 0
    for kind, hi, side, lat, off in (('LF01a_Laundry_Full', 10, 1, .5, 2.3), ('LF01b_Laundry_Sheet', 12, -1, 0, 2.2), ('LF01c_Laundry_Towels', 13, 1, .4, 2.4)):
        c, f, pp, w, dd = _fd(hi); h = _wall(hi, pp * side, 1.2, lat)
        if h is None: print('PROP miss', kind, hi + 1, flush=True); continue
        loc, n = h; q = loc + n * off; q.z = ground_z(q.x, q.y)
        _put(kind, q, math.atan2(n.x, -n.y), 'H%02d' % (hi + 1)); n_ += 1
        tl = Vector((-n.y, n.x, 0))
        cp_ = q + n * 4.5 + tl * 2.5; cp_.z = ground_z(cp_.x, cp_.y) + 1.6
        SHOTS['PR_LAUN%d' % (hi + 1)] = (tuple(cp_), tuple(q + Vector((0, 0, 1.0))), 28)
    HANG = [('LF02a_Lantern_Red', 5, -1.1), ('LF02a_Lantern_Red', 5, 1.1), ('LF02d_Lantern_String', 0, 1.3), ('LF02c_Lantern_White', 14, -1.2), ('LF02b_Lantern_Torn', 12, .9),
            ('LF03a_DriedGoods_Corn', 13, -2.0), ('LF03b_DriedGoods_Chili', 13, -1.4), ('LF03c_DriedGoods_Garlic', 4, 2.0), ('LF03d_DriedGoods_Greens', 10, -1.8)]
    for kind, hi, lat in HANG:
        c, f, pp, w, dd = _fd(hi); h = _wall(hi, f, 1.5, lat)
        if h is None: print('PROP miss', kind, hi + 1, flush=True); continue
        loc, n = h; ez = _eave(loc, n, .35 if kind.startswith('LF03') else .5)
        if ez is None or ez - ground_z(loc.x, loc.y) > 4.5: print('PROP no eave', kind, hi + 1, flush=True); continue
        q = loc + n * (.3 if kind.startswith('LF03') else .5); q.z = ez - .02
        _put(kind, q, math.atan2(n.x, -n.y) + rp.uniform(-.2, .2), 'H%02d' % (hi + 1)); n_ += 1
        if kind == 'LF02a_Lantern_Red' and lat < 0:
            SHOTS['PR_LANT'] = (tuple(q + n * 6 + Vector((0, 0, -1.2))), tuple(q + Vector((0, 0, -.8))), 30)
        if kind == 'LF03a_DriedGoods_Corn':
            SHOTS['PR_DRY'] = (tuple(q + n * 4.5 + pp * .8 + Vector((0, 0, -1.4))), tuple(q + Vector((0, 0, -.6))), 30)
    for nm in LOADED:
        o = bpy.data.objects.get(nm)
        if o is not None: bpy.data.objects.remove(o, do_unlink=True)
    for o in [o for o in bpy.data.objects if o.name.startswith('Review ')]: bpy.data.objects.remove(o, do_unlink=True)
    print('PROPS PLACED', n_, flush=True)
    sc['PR_SHOTS'] = repr({k: v for k, v in SHOTS.items() if k.startswith('PR_')})
if 'PR_SHOTS' in sc.keys():
    SHOTS.update({k: v for k, v in eval(sc['PR_SHOTS']).items() if k not in SHOTS})
if 'hideprops' in AV:
    for o in bpy.data.objects:
        if o.name.startswith('ZONE_PROP_'):
            for ch in [o] + list(o.children_recursive): ch.hide_render = True
# ---------------- 12/16 門口掛件（Codex LF04/LF05 v002，Claude 審過）：門簾掛主門、竹簾掛一樓窗、竹椅竹躺椅放門旁 ----------------
if 'doorway' in AV:
    import random, re
    rd = random.Random(1617); dg = bpy.context.evaluated_depsgraph_get()
    _src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
    _ns = {}; _hs = _src[_src.index('HOUSES = ['):]; _hs = _hs[:_hs.index('\n]') + 2]; exec(_hs, _ns); HOUSES = _ns['HOUSES']
    def _bb(o):
        e = o.evaluated_get(dg); bb = [e.matrix_world @ Vector(c) for c in e.bound_box]
        mn = Vector((min(p.x for p in bb), min(p.y for p in bb), min(p.z for p in bb))); mx = Vector((max(p.x for p in bb), max(p.y for p in bb), max(p.z for p in bb)))
        return (mn + mx) / 2, mx - mn
    def _outside(p):
        ok, l, _, _, ob, _ = sc.ray_cast(dg, Vector((p.x, p.y, 60)), Vector((0, 0, -1)), distance=90)
        return ok and not (ob.name[:1] == 'H' and ob.name[1:3].isdigit())
    def _normal(hid, c, kind='D'):
        x, y, w, dd, fl, face, nm = HOUSES[hid - 1]; hc = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - hc).normalized(); pp = Vector((-f.y, f.x, 0))
        best = None
        rel = Vector((c.x - hc.x, c.y - hc.y, 0))
        for ax in (f, -f, pp, -pp):
            if rel.dot(ax) < .5: continue
            q = c + ax * 1.6
            if not _outside(q): continue
            # 外面要看得到天空（屋裡往上會打到屋頂）
            oku, *_ = sc.ray_cast(dg, Vector((q.x, q.y, c.z + .3)), Vector((0, 0, 1)), distance=8)
            if oku: continue
            ok, l, nr, _, ob, _ = sc.ray_cast(dg, Vector((q.x, q.y, c.z)), -ax, distance=3)
            if not ok: continue
            bn = ob.name
            hitok = bn.startswith('H%02d_' % hid) and (('_D' in bn) if kind == 'D' else ('_W' in bn or '_K' in bn))
            dd_ = (l - Vector((q.x, q.y, c.z))).length
            if not hitok or abs(dd_ - 1.6) > .45: continue
            if best is None or dd_ < best[0]: best = (dd_, ax, l)
        return best
    def _cam(tgt, ax, dist=4.5, up=-.5):
        tl = Vector((-ax.y, ax.x, 0))
        for ang in (0, .35, -.35, .7, -.7):
            for dm in (1, .75, .55):
                d = (ax * math.cos(ang) + tl * math.sin(ang)) * dist * dm
                cp = tgt + d; cp.z = max(tgt.z + up, ground_z(cp.x, cp.y) + 1.3)
                v = cp - tgt; ok, *_ = sc.ray_cast(dg, tgt + v.normalized() * .25, v.normalized(), distance=v.length - .25)
                if not ok: return cp
        return tgt + ax * dist
    OPEN = {}
    for o in bpy.data.objects:
        b = re.sub(r'\.\d+$', '', o.name)
        m = re.match(r'H(\d\d)_D(\d+)_dleaf$', b) or re.match(r'H(\d\d)_.*W\d+_paper$', b)
        if m and o.type == 'MESH' and not o.hide_render:
            c, d = _bb(o); OPEN.setdefault(('D' if 'dleaf' in b else 'W', int(m.group(1))), []).append((c, d, o.name))
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-doorway/out/A1_Doorway_v002.blend', link=False) as (s_, d_): d_.objects = [n for n in s_.objects if 'LOD0' in n]
    LOADED = []
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o); LOADED.append(o.name)
    def _put(kind, p, rz, sx, tag):
        r = dup_tree(bpy.data.objects[kind + '_LOD0']); r.name = 'ZONE_PROP_%s_%s' % (tag, kind)
        r.location = p; r.rotation_euler = (0, 0, rz); r.scale = (sx, 1, 1); return r
    for o in [o for o in bpy.data.objects if o.name.startswith('ZONE_PROP_') and ('_LF04' in o.name or '_LF05' in o.name) and o.parent is None]:
        for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch, do_unlink=True)
    n_ = 0; used = set()
    # 門簾：每戶只掛一個門（主門 D0 優先），挑 8 戶
    DOORH = [1, 4, 5, 8, 11, 14, 19, 22, 25, 26]
    for hid in DOORH:
        ds = sorted(OPEN.get(('D', hid), []), key=lambda t: t[2])
        for c, d, nm in ds:
            if c.z > 2.6: continue
            nb = _normal(hid, c)
            if nb is None: continue
            _, ax, l = nb; wdt = max(d.x, d.y) if abs(ax.x) < .5 and abs(ax.y) < .5 else (d.y if abs(ax.x) > abs(ax.y) else d.x)
            top = c.z + d.z / 2 + .06
            q = Vector((l.x, l.y, top)) + ax * .06
            sx = max(.75, min(1.25, (wdt + .35) / 1.27))
            _put('LF04a', q, math.atan2(ax.x, -ax.y), sx, 'H%02d' % hid); n_ += 1; used.add(('D', hid))
            if len([k for k in SHOTS if k.startswith('DW_DOOR')]) < 2:
                t_ = q + Vector((0, 0, -.9)); SHOTS['DW_DOOR%d' % hid] = (tuple(_cam(t_, ax, 5)), tuple(t_), 30)
            break
    # 竹簾：一樓窗，捲起為主、放下破的兩個
    WINH = [2, 3, 6, 9, 10, 12, 13, 15, 18, 20, 21, 24, 26]
    kinds = ['LF04b'] * 9 + ['LF04c'] * 2; rd.shuffle(kinds); ki = 0
    for hid in WINH:
        if ki >= len(kinds): break
        ws = [t for t in OPEN.get(('W', hid), []) if t[0].z < 2.6 and max(t[1].x, t[1].y) > .45]
        rd.shuffle(ws); nb = None
        for c, d, nm in ws:
            nb = _normal(hid, c, 'W')
            if nb is not None: break
        if nb is None: continue
        _, ax, l = nb; wdt = d.y if abs(ax.x) > abs(ax.y) else d.x
        kind = kinds[ki]; ki += 1
        q = Vector((l.x, l.y, c.z + d.z / 2 + .12)) + ax * .27
        sx = max(.65, min(1.2, (wdt + .25) / (1.22 if kind == 'LF04b' else 1.02)))
        r_ = _put(kind, q, math.atan2(ax.x, -ax.y), sx, 'H%02d' % hid); n_ += 1
        if kind == 'LF04c': r_.scale.z = max(.5, min(1.0, (d.z + .3) / 1.5))
        if kind == 'LF04c' and 'DW_BROKEN' not in SHOTS:
            t_ = q + Vector((0, 0, -.7)); SHOTS['DW_BROKEN'] = (tuple(_cam(t_, ax, 4)), tuple(t_), 30)
        if kind == 'LF04b' and 'DW_BLIND' not in SHOTS:
            t_ = q + Vector((0, 0, -.6)); SHOTS['DW_BLIND'] = (tuple(_cam(t_, ax, 4)), tuple(t_), 30)
    # 竹椅、竹躺椅：門旁簷下，背靠牆
    CH = [(4, 'LF05a', 1.5), (8, 'LF05a', -1.4), (14, 'LF05b', -2.2), (19, 'LF05a', 1.5), (25, 'LF05b', 2.0), (11, 'LF05a', -1.5)]
    for hid, kind, lat in CH:
        ds = sorted(OPEN.get(('D', hid), []), key=lambda t: t[2])
        if not ds: continue
        c, d, nm = ds[0]; nb = _normal(hid, c)
        if nb is None: continue
        _, ax, l = nb; tl = Vector((-ax.y, ax.x, 0))
        for k in (1, -1):
            q = Vector((l.x, l.y, 0)) + ax * (.55 if kind == 'LF05a' else .9) + tl * lat * k; q.z = ground_z(q.x, q.y)
            hit = [o for o in bpy.data.objects if o.name.startswith(('ZONE_PROP_', 'ZONE_YARD', 'ANNEX_', 'ZONE_WALL_')) and o.parent is None and (o.location.xy - q.xy).length < 1.2]
            okg, lg, _, _, og, _ = sc.ray_cast(dg, Vector((q.x, q.y, q.z + 3)), Vector((0, 0, -1)), distance=6)
            gname = og.name if okg else ''
            print('CHAIRTRY', hid, kind, k, gname, round(lg.z - q.z, 2) if okg else None, len(hit), flush=True)
            if not hit and okg and abs(lg.z - q.z) < .25 and not any(t in gname for t in ('Road', 'road', 'Path', 'path', 'Way', 'Plaza', 'Wall', 'Fence')): break
        else: continue
        rz = math.atan2(ax.x, -ax.y) + (math.radians(90) if kind == 'LF05b' else 0) + rd.uniform(-.25, .25)
        clear_rect(q.x, q.y, .9, .9)
        _put(kind, q, rz, 1, 'H%02d' % hid); n_ += 1
        key = 'DW_LOUNGE' if kind == 'LF05b' else 'DW_CHAIR'
        if key not in SHOTS:
            t_ = q + Vector((0, 0, .5)); SHOTS[key] = (tuple(_cam(t_, ax, 4, 1.0)), tuple(t_), 30)
    # 春聯（Codex LF08 v001）：新貼、去年褪色、撕破殘片；油紙傘（LF09）撐開曬或收起靠牆
    for o in [o for o in bpy.data.objects if o.name.startswith('ZONE_PROP_') and ('_LF08' in o.name or '_LF09' in o.name) and o.parent is None]:
        for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch, do_unlink=True)
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-couplets/out/A1_Couplets_v001.blend', link=False) as (s2, d2): d2.objects = [n for n in s2.objects if 'LOD0' in n]
    for o in d2.objects:
        if o is not None: sc.collection.objects.link(o); LOADED.append(o.name)
    curt = {int(o.name[11:13]) for o in bpy.data.objects if o.name.startswith('ZONE_PROP_H') and o.name.endswith('_LF04a')}
    COUP = [(5, 'LF08a'), (6, 'LF08a'), (7, 'LF08a'), (17, 'LF08a'), (9, 'LF08b'), (12, 'LF08b'), (16, 'LF08b'), (23, 'LF08b'), (13, 'LF08c'), (20, 'LF08c'), (24, 'LF08b')]
    nc = 0
    for hid, kind in COUP:
        ds = sorted(OPEN.get(('D', hid), []), key=lambda t: t[2])
        for c, d, nm in ds:
            if c.z > 2.6: continue
            nb = _normal(hid, c)
            if nb is None: continue
            _, ax, l = nb; tl = Vector((-ax.y, ax.x, 0)); wdt = d.y if abs(ax.x) > abs(ax.y) else d.x; hgt = d.z; gz = c.z - d.z / 2
            # 牆面：門洞旁邊 0.4 m 的牆
            wp = None
            for sg in (1, -1):
                o_ = Vector((c.x, c.y, c.z)) + tl * sg * (wdt / 2 + .4) + ax * 1.5
                ok, lw, nw, _, obw, _ = sc.ray_cast(dg, o_, -ax, distance=2.5)
                if ok and obw.name.startswith('H%02d_' % hid): wp = lw; break
            if wp is None: continue
            dep = (wp - l).dot(ax)                    # 牆面比門板外凸多少
            rz = math.atan2(ax.x, -ax.y)
            base = Vector((l.x, l.y, gz)) + ax * dep
            for part in ('Upper', 'Lower', 'Lintel', 'Fortune'):
                src = bpy.data.objects.get('%s_LOD0_%s' % (kind, part))
                if src is None: continue
                if part == 'Fortune' and hid in curt: continue
                r = dup_tree(src); r.name = 'ZONE_PROP_H%02d_%s_%s' % (hid, kind, part); r.rotation_euler = (0, 0, rz)
                off = src.location.copy()                 # 原檔三套並排，扣掉各自的 x 偏移
                shx = {'Upper': (wdt - 1.0) / 2, 'Lower': -(wdt - 1.0) / 2}.get(part, 0); shz = (hgt - 2.0) if part == 'Lintel' else 0
                p_ = base + tl * shx + Vector((0, 0, shz)) + ax * .004
                if part == 'Fortune': p_ = Vector((l.x, l.y, gz)) + ax * .006 + Vector((0, 0, (hgt - 2.0) * .5))
                r.matrix_world = Matrix.Translation(p_) @ Matrix.Rotation(rz, 4, 'Z')        # 網格以那套的門洞中心為原點
            # 貼春聯前把門框、春聯範圍裡的爬牆藤剪掉（藤是房子的一部分 H##_Vine*）
            cut = 0
            for vo in [o for o in bpy.data.objects if o.name.startswith('H%02d_Vine' % hid) and o.type == 'MESH']:
                M = vo.matrix_world; hitv = False
                for v in vo.data.vertices:
                    w = M @ v.co; rel = w - base; lat_ = abs(rel.dot(tl)); dz = w.z - gz; dp = rel.dot(ax)
                    if -.3 < dp < .9 and ((lat_ < wdt / 2 + .5 and -.1 < dz < hgt + .5)): hitv = True; break
                if not hitv: continue
                if vo.data.users > 1: vo.data = vo.data.copy()
                bm = bmesh.new(); bm.from_mesh(vo.data)
                kill = []
                for v in bm.verts:
                    w = M @ v.co; rel = w - base; lat_ = abs(rel.dot(tl)); dz = w.z - gz; dp = rel.dot(ax)
                    if -.3 < dp < .9 and lat_ < wdt / 2 + .5 and -.1 < dz < hgt + .5: kill.append(v)
                bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(vo.data); bm.free(); cut += len(kill)
            if cut: print('VINE CUT', hid, cut, flush=True)
            nc += 1
            if 'DW_COUP_%s' % kind not in SHOTS:
                t_ = Vector((l.x, l.y, gz + 1.3)); SHOTS['DW_COUP_%s' % kind] = (tuple(_cam(t_, ax, 4.5, .2)), tuple(t_), 32)
            break
    UMB = [(18, 'LF09a'), (10, 'LF09a'), (3, 'LF09b'), (22, 'LF09b')]
    for hid, kind in UMB:
        ds = sorted(OPEN.get(('D', hid), []), key=lambda t: t[2])
        if not ds: continue
        c, d, nm = ds[0]; nb = _normal(hid, c)
        if nb is None: continue
        _, ax, l = nb; tl = Vector((-ax.y, ax.x, 0)); wdt = d.y if abs(ax.x) > abs(ax.y) else d.x
        if kind == 'LF09b':
            q = Vector((l.x, l.y, 0)) + tl * (wdt / 2 + .7) + ax * .22
            okq, lq, *_ = sc.ray_cast(dg, Vector((q.x, q.y, c.z + .5)), Vector((0, 0, -1)), distance=4)
        else:
            q = Vector((l.x, l.y, 0)) + ax * 2.6 + tl * rd.uniform(-1.5, 1.5)
        q.z = lq.z if kind == 'LF09b' and okq else ground_z(q.x, q.y)
        r = dup_tree(bpy.data.objects[kind + '_LOD0']); r.name = 'ZONE_PROP_H%02d_%s' % (hid, kind)
        r.location = q; r.rotation_euler = (0, 0, math.atan2(ax.x, -ax.y) + (rd.uniform(0, 6.28) if kind == 'LF09a' else 0))
        if kind == 'LF09a': clear_rect(q.x, q.y, .6, .6)
        nc += 1
        if 'DW_UMB_%s' % kind not in SHOTS:
            t_ = q + Vector((0, 0, .5)); SHOTS['DW_UMB_%s' % kind] = (tuple(_cam(t_, ax, 3.5, 1.0)), tuple(t_), 32)
    # 紡車（LF10）、竹鳥籠（LF11）（Codex v002）：老夫婦 H05 簷下紡線、掛鳥籠；村北 H16 閒置紡車；H22 門旁鳥籠放凳上
    for o in [o for o in bpy.data.objects if o.name.startswith('ZONE_PROP_') and ('_LF10' in o.name or '_LF11' in o.name) and o.parent is None]:
        for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch, do_unlink=True)
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-spinning/out/A1_Spinning_v002.blend', link=False) as (s3, d3): d3.objects = [n for n in s3.objects if 'LOD0' in n]
    for o in d3.objects:
        if o is not None: sc.collection.objects.link(o); LOADED.append(o.name)
    SPIN = [(17, 'LF10a', 2.1, 1.1), (17, 'LF11a', -1.9, .45), (16, 'LF10b', 2.0, .45), (22, 'LF11b', 1.5, .55)]
    for hid, kind, lat, out in SPIN:
        ds = sorted(OPEN.get(('D', hid), []), key=lambda t: t[2])
        nb = None
        for c, d, nm in ds:
            if c.z < 2.6: nb = _normal(hid, c)
            if nb is not None: break
        if nb is None:                                   # 找不到門：直接朝房子正面打射線找牆
            x_, y_, w_, d_, fl_, face_, nm_ = HOUSES[hid - 1]; hc = Vector((x_, y_, 0)); f_ = (Vector((face_[0], face_[1], 0)) - hc).normalized(); pp_ = Vector((-f_.y, f_.x, 0))
            for lat_try in (lat, -lat, lat * .5):
                o_ = hc + f_ * (max(w_, d_) * .5 + 3) + pp_ * lat_try; o_.z = ground_z(o_.x, o_.y) + 1.2
                ok, lw, nw, _, obw, _ = sc.ray_cast(dg, o_, -f_, distance=12)
                if ok and obw.name.startswith('H%02d_' % hid) and abs(nw.z) < .3:
                    ax = Vector((nw.x, nw.y, 0)).normalized(); nb = (0, ax, lw); c = Vector((lw.x, lw.y, o_.z)); lat = 0; break
        if nb is None: print('SPIN miss', kind, hid, flush=True); continue
        _, ax, l = nb; tl = Vector((-ax.y, ax.x, 0))
        q = Vector((l.x, l.y, 0)) + tl * lat + ax * out
        okf, lf, *_ = sc.ray_cast(dg, Vector((q.x, q.y, c.z + .5)), Vector((0, 0, -1)), distance=4); fz = lf.z if okf else ground_z(q.x, q.y)
        if fz - ground_z(q.x, q.y) > .7: fz = ground_z(q.x, q.y)        # 打到架子或桌面：改用地面
        if kind == 'LF11a':
            oke, le, _, _, obe, _ = sc.ray_cast(dg, Vector((q.x, q.y, fz + 1.8)), Vector((0, 0, 1)), distance=4)
            print('SPIN eave', hid, oke and (obe.name, round(le.z - fz, 2)), tuple(round(v, 1) for v in q), flush=True)
            if not oke or le.z - fz > 3.6: print('SPIN no eave', hid, flush=True); continue
            q.z = le.z - .02
        else: q.z = fz
        r = dup_tree(bpy.data.objects[kind + '_LOD0']); r.name = 'ZONE_PROP_H%02d_%s' % (hid, kind)
        r.location = q; r.rotation_euler = (0, 0, math.atan2(ax.x, -ax.y) + (rd.uniform(-.15, .15)))
        if kind != 'LF11a': clear_rect(q.x, q.y, .8, .6)
        nc += 1
        key = 'DW_SPIN_%s' % kind
        if key not in SHOTS:
            t_ = q + Vector((0, 0, .5 if kind != 'LF11a' else -.3)); SHOTS[key] = (tuple(_cam(t_, (ax + tl * .5).normalized(), 3.5, .9 if kind != 'LF11a' else -1.2)), tuple(t_), 32)
    # 小孩玩具（LF12）、竹搖籃（LF13）（Codex v002）：老樟樹下廣場散著陀螺、竹馬；村北 H17 院子鐵環毽子；H08 竹蜻蜓；H09 簷下搖籃
    for o in [o for o in bpy.data.objects if o.name.startswith('ZONE_PROP_') and ('_LF12' in o.name or '_LF13' in o.name) and o.parent is None]:
        for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch, do_unlink=True)
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-kids/out/A1_Kids_v002.blend', link=False) as (s4, d4): d4.objects = [n for n in s4.objects if 'LOD0' in n]
    for o in d4.objects:
        if o is not None: sc.collection.objects.link(o); LOADED.append(o.name)
    def _kput(kind, q, rz, tag):
        r = dup_tree(bpy.data.objects[kind + '_LOD0']); r.name = 'ZONE_PROP_%s_%s' % (tag, kind)
        src = bpy.data.objects[kind + '_LOD0']; off = Vector((src.location.x, src.location.y, 0))
        r.location = q; r.rotation_euler = (0, 0, rz); return r
    # 廣場：老樟樹平台外圈的鋪面上
    placed_pl = 0
    for k in range(400):
        if placed_pl >= 2: break
        a_ = rd.uniform(0, 6.283); r0 = rd.uniform(8, 13); x, y = r0 * math.cos(a_), r0 * math.sin(a_)
        okp, lp, _, _, obp, _ = sc.ray_cast(dg, Vector((x, y, 2.5)), Vector((0, 0, -1)), distance=5)
        if not okp or not obp.name.startswith('PZ_Paving') or lp.z > ground_z(x, y) + .4: continue
        kind = ('LF12b', 'LF12a')[placed_pl]
        _kput(kind, Vector((x, y, lp.z)), rd.uniform(0, 6.28), 'Plaza'); placed_pl += 1
        if kind == 'LF12a':
            t_ = Vector((x, y, lp.z + .2)); dv = Vector((x, y, 0)).normalized()
            SHOTS['DW_KIDS_Plaza'] = (tuple(_cam(t_, dv, 2.2, 1.2)), tuple(t_), 32)
    KIDS = [(17, 'LF12c', -1.0, 2.6), (17, 'LF12d', 1.0, 2.2), (8, 'LF12e', .9, 1.3), (9, 'LF13', -1.9, .9)]
    for hid, kind, lat, out in KIDS:
        ds = sorted(OPEN.get(('D', hid), []), key=lambda t: t[2]); nb = None
        for c, d, nm in ds:
            if c.z < 2.6: nb = _normal(hid, c)
            if nb is not None: break
        if nb is None:
            x_, y_, w_, d_, fl_, face_, nm_ = HOUSES[hid - 1]; hc = Vector((x_, y_, 0)); f_ = (Vector((face_[0], face_[1], 0)) - hc).normalized(); pp_ = Vector((-f_.y, f_.x, 0))
            for lat_try in (0, 1.5, -1.5):
                o_ = hc + f_ * (max(w_, d_) * .5 + 3) + pp_ * lat_try; o_.z = ground_z(o_.x, o_.y) + 1.2
                ok, lw, nw, _, obw, _ = sc.ray_cast(dg, o_, -f_, distance=12)
                if ok and obw.name.startswith('H%02d_' % hid) and abs(nw.z) < .3:
                    ax = Vector((nw.x, nw.y, 0)).normalized(); nb = (0, ax, lw); c = Vector((lw.x, lw.y, o_.z)); break
        if nb is None: print('KIDS miss', kind, hid, flush=True); continue
        _, ax, l = nb; tl = Vector((-ax.y, ax.x, 0))
        q = Vector((l.x, l.y, 0)) + tl * lat + ax * out
        okf, lf, _, _, obf, _ = sc.ray_cast(dg, Vector((q.x, q.y, c.z + .5)), Vector((0, 0, -1)), distance=4); fz = lf.z if okf else ground_z(q.x, q.y)
        if okf and any(t in obf.name for t in ('Wall', 'Fence', 'Curb', 'Edge')):
            print('KIDS on wall', kind, hid, obf.name, flush=True); q = q - ax * .5; okf, lf, *_ = sc.ray_cast(dg, Vector((q.x, q.y, c.z + .5)), Vector((0, 0, -1)), distance=4); fz = lf.z if okf else ground_z(q.x, q.y)
        if fz - ground_z(q.x, q.y) > .7: fz = ground_z(q.x, q.y)
        q.z = fz
        _kput(kind, q, math.atan2(ax.x, -ax.y) + rd.uniform(-.5, .5), 'H%02d' % hid); clear_rect(q.x, q.y, .6, .6); nc += 1
        key = 'DW_KIDS_%s' % kind
        t_ = q + Vector((0, 0, .2)); SHOTS[key] = (tuple(_cam(t_, (ax + tl * .4).normalized(), 2.0 if kind in ('LF12e', 'LF12d', 'LF12c') else 2.6, 1.0)), tuple(t_), 32)
    print('COUPLETS PLACED', nc, flush=True)
    for nm in LOADED:
        o = bpy.data.objects.get(nm)
        if o is not None: bpy.data.objects.remove(o, do_unlink=True)
    print('DOORWAY PLACED', n_, sorted(k for k in SHOTS if k.startswith('DW_')), flush=True)
    sc['DW_SHOTS'] = repr({k: v for k, v in SHOTS.items() if k.startswith('DW_')})
# ---------------- 12/16 店家幌子（Codex LF06 v002）＋老樟樹下鞦韆（LF07）----------------
if 'shopsigns' in AV:
    import random
    _src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
    _ns = {}; _hs = _src[_src.index('HOUSES = ['):]; _hs = _hs[:_hs.index('\n]') + 2]; exec(_hs, _ns); HOUSES = _ns['HOUSES']
    rs = random.Random(66); dg = bpy.context.evaluated_depsgraph_get()
    def _fd(hi):
        x, y, w, dd, fl, face, nm = HOUSES[hi]; c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); return c, f, Vector((-f.y, f.x, 0)), w, dd
    def _wall(hi, d, z, lat):
        c, f, pp, w, dd = _fd(hi)
        o = c + d * (max(w, dd) * .5 + 2.5) + pp * lat; tgt = c + pp * lat
        for zz in (z, z - .4, z + .5):
            o.z = ground_z(o.x, o.y) + zz
            ok, loc, nrm, _, ob, _ = sc.ray_cast(dg, o, Vector(((tgt - o).x, (tgt - o).y, 0)).normalized(), distance=30)
            if ok and ob is not None and abs(nrm.z) < .3 and ob.name[:1] == 'H' and ob.name[1:3].isdigit() and (loc.xy - c.xy).length < max(w, dd) * .85:
                return loc, Vector((nrm.x, nrm.y, 0)).normalized()
        return None
    def _eave(loc, n, out=.45):
        ok, l2, _, _, _, _ = sc.ray_cast(dg, loc + n * out + Vector((0, 0, .2)), Vector((0, 0, 1)), distance=6)
        return l2.z if ok else None
    def _clearcam(tgt, ax, dist):
        tl = Vector((-ax.y, ax.x, 0))
        for ang in (.35, -.35, 0, .7, -.7):
            for dm in (1, .7):
                cp = tgt + (ax * math.cos(ang) + tl * math.sin(ang)) * dist * dm; cp.z = max(tgt.z - .6, ground_z(cp.x, cp.y) + 1.5)
                v = cp - tgt; ok, *_ = sc.ray_cast(dg, tgt + v.normalized() * .3, v.normalized(), distance=v.length - .3)
                if not ok: return cp
        return tgt + ax * dist
    with bpy.data.libraries.load('D:/chengtian/1-進行中/codex-a1-shopsigns/out/A1_ShopSigns_v002.blend', link=False) as (s_, d_): d_.objects = [n for n in s_.objects if 'LOD0' in n]
    for o in [o for o in bpy.data.objects if o.name.startswith('ZONE_SIGN_') and o.parent is None]:
        for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch, do_unlink=True)
    LOADED = []
    for o in d_.objects:
        if o is not None: sc.collection.objects.link(o); LOADED.append(o.name)
    def _put(kind, p, rz, tag, sz=1.0):
        r = dup_tree(bpy.data.objects[kind + '_LOD0']); r.name = 'ZONE_SIGN_%s_%s' % (tag, kind)
        r.location = p; r.rotation_euler = (0, 0, rz); r.scale = (1, 1, sz); return r
    n_ = 0
    for kind, hi, lat in (('LF06b_Tea', 5, 1.4), ('LF06d_Sundries', 14, -1.5), ('LF06c_Gourd', 0, 1.3)):
        c, f, pp, w, dd = _fd(hi); h = None
        h = ez = None
        for l_ in (lat, -lat, lat * 1.8, -lat * 1.8, 0, 2.6, -2.6):
            h = _wall(hi, f, 1.6, l_)
            if h is None: continue
            ez = _eave(h[0], h[1], .6)
            if ez is not None and ez - ground_z(h[0].x, h[0].y) < 5.6: break
            ez = None
        if h is None or ez is None: print('SIGN miss', kind, hi + 1, flush=True); continue
        loc, n = h
        okf, lf, *_ = sc.ray_cast(dg, Vector((loc.x, loc.y, loc.z)) + n * .3, Vector((0, 0, -1)), distance=4); fz = lf.z if okf else ground_z(loc.x, loc.y)
        q = loc + n * .6; q.z = ez - .03
        # 店門前有布棚（雨遮）的話，掛在布棚最外緣的竹竿下
        for dd_ in [3.4 - .2 * k for k in range(15)]:
            p0 = loc + n * dd_; okA, lA, _, _, obA, _ = sc.ray_cast(dg, Vector((p0.x, p0.y, fz + 4.2)), Vector((0, 0, -1)), distance=4.2)
            if okA and 2.0 < lA.z - fz < 3.3 and not (obA.name[:1] == 'H' and obA.name[1:3].isdigit()):
                q = Vector((p0.x, p0.y, lA.z - .06)) + n * .12; print('SIGN awning', kind, obA.name, round(dd_, 1), round(lA.z - fz, 2), flush=True); break
        # 屋簷太高（二樓簷）時改用鐵鉤吊在一樓高度，離牆 0.5 m
        if q.z - fz > 3.4: q = loc + n * .5; q.z = fz + 3.2
        # 幌子要從簷下垂下來，底端離地至少 1.9 m
        hang = 1.76 if kind == 'LF06b_Tea' else .87

        sz_ = 1.0
        if q.z - hang < fz + 1.6: sz_ = max(.55, (q.z - fz - 1.6) / hang)
        _put(kind, q, math.atan2(n.x, -n.y) + (math.pi / 2 if kind != 'LF06d_Sundries' else 0), 'H%02d' % (hi + 1), sz_); n_ += 1
        print('SIGN at', kind, tuple(round(v, 2) for v in q), 'floor', round(fz, 2), 'sz', round(sz_, 2), flush=True)
        tl_ = Vector((-n.y, n.x, 0)); t_ = q + Vector((0, 0, -hang * .6)); SHOTS['SG_%s' % kind[5:]] = (tuple(_clearcam(t_, (tl_ * .85 + n * .5).normalized(), 6)), tuple(t_), 30)
    # 酒旗：插在 H03 兩層店住門前一側的地上
    c, f, pp, w, dd = _fd(2)
    for l_ in (3.0, -3.0, 4.0, -4.0):
        h = _wall(2, f, 1.5, l_)
        if h is None: continue
        loc, n = h; q = loc + n * 1.4
        okf, lf, *_ = sc.ray_cast(dg, Vector((q.x, q.y, loc.z)), Vector((0, 0, -1)), distance=4); q.z = (lf.z if okf else ground_z(q.x, q.y)) - .05
        _put('LF06a_Wine', q, math.atan2(n.x, -n.y) + math.pi / 2, 'H03'); n_ += 1
        tl_ = Vector((-n.y, n.x, 0)); t_ = q + Vector((0, 0, 2.4)); SHOTS['SG_Wine'] = (tuple(_clearcam(t_, (tl_ * .8 + n * .6).normalized(), 8)), tuple(t_), 34); break
    # 鞦韆：樟樹的粗枝都太高，改掛在柿子樹一根 2.8–4.4 m 高、往外伸的枝上（村北 H17 院子的柿子樹優先）
    best = None
    for tn in ('ZONE_PERSIM_H17', 'ZONE_PERSIM_H08', 'ZONE_PERSIM_H21', 'ZONE_PERSIM_H24'):
        tr = bpy.data.objects.get(tn)
        if tr is None: continue
        T = tr.matrix_world.translation; gz0 = ground_z(T.x, T.y)
        for ch in tr.children_recursive:
            if not ch.name.startswith('Limb') or ch.type != 'MESH': continue
            M = ch.matrix_world
            for v in list(ch.data.vertices)[::3]:
                w = M @ v.co; hd = (w.xy - T.xy).length; hz = w.z - gz0
                if 1.4 < hd < 2.8 and 2.8 < hz < 4.4:
                    sc_ = abs(hz - 3.3) + abs(hd - 2.0) * .5
                    if best is None or sc_ < best[0]: best = (sc_, w.copy(), T.copy(), tn)
        if best is not None: break
    print('SWING', best and (best[3], tuple(round(v, 1) for v in best[1])), flush=True)
    if best:
        _, w, T, tn = best; gz = ground_z(w.x, w.y); sz = max(.8, min(1.4, (w.z - .1 - gz - .5) / 2.77))
        rd_ = (w - T); rd_.z = 0; rd_.normalize()
        _put('LF07_Swing', Vector((w.x, w.y, w.z - .08)), math.atan2(rd_.y, rd_.x), tn[-3:], sz); n_ += 1
        clear_rect(w.x, w.y, 1.0, 1.0)
        t_ = Vector((w.x, w.y, gz + 1.4)); SHOTS['SG_Swing'] = (tuple(_clearcam(t_, Vector((-rd_.y, rd_.x, 0)), 6)), tuple(t_), 32)
    for nm in LOADED:
        o = bpy.data.objects.get(nm)
        if o is not None: bpy.data.objects.remove(o, do_unlink=True)
    print('SIGNS PLACED', n_, sorted(k for k in SHOTS if k.startswith('SG_')), flush=True)
    sc['SG_SHOTS'] = repr({k: v for k, v in SHOTS.items() if k.startswith('SG_')})
if 'SG_SHOTS' in sc.keys():
    SHOTS.update({k: v for k, v in eval(sc['SG_SHOTS']).items() if k not in SHOTS})
if 'hidesg' in AV:
    for o in bpy.data.objects:
        if o.name.startswith('ZONE_SIGN_'):
            for ch in [o] + list(o.children_recursive): ch.hide_render = True
if 'hidedw' in AV:
    for o in bpy.data.objects:
        if o.name.startswith('ZONE_PROP_') and any(t in o.name for t in ('_LF04', '_LF05', '_LF08', '_LF09', '_LF10', '_LF11', '_LF12', '_LF13')):
            for ch in [o] + list(o.children_recursive): ch.hide_render = True
# ---------------- 12/16 草寮、稻架周圍踩出一圈：草變稀、變矮（不是整片挖掉） ----------------
if 'trample' in AV:
    import random
    rt = random.Random(77); BOX = []
    for o in bpy.data.objects:
        if o.name.startswith('ZONE_FIELD_') and o.parent is None:
            pts = []
            for ch in [o] + list(o.children_recursive):
                if ch.type == 'MESH': pts += [ch.matrix_world @ Vector(c) for c in ch.bound_box]
            if pts: BOX.append((min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)))
    def _dist(x, y):
        best = 99
        for x0, x1, y0, y1 in BOX:
            dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1); best = min(best, math.hypot(dx, dy))
        return best
    for nm in ('V_GroundCover', 'V_Ground2', 'V_GroundCover_E', 'V_Ground2_E'):
        o = bpy.data.objects.get(nm)
        if not o: continue
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world; kill = []
        for v in bm.verts:
            w = M @ v.co; d = _dist(w.x, w.y)
            if d < .05: kill.append(v)
            elif d < 1.2 and rt.random() < .5: kill.append(v)
            elif d < 2.4 and rt.random() < .22: kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
        print('TRAMPLE', nm, len(kill), flush=True)
if 'DW_SHOTS' in sc.keys():
    SHOTS.update({k: v for k, v in eval(sc['DW_SHOTS']).items() if k not in SHOTS})
# ---------------- 12/16 兩層樓房子補二樓窗（使用者：「有些房子二樓沒窗戶怪怪的」）：山牆、背牆二樓空白處挖洞裝窗戶套件 ----------------
if 'upwin' in AV:
    import random
    _A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
    _g = globals(); _g['sc'] = sc; _g['R'] = random.Random(161)
    exec(open(_A1 + 'qx_house_lib.py', encoding='utf-8').read(), _g); _g['load_lib'](_g, seed=161)
    _g['WINDOW_KIT_LIB'] = True
    exec(open(_A1 + 'qx_window_kit.py', encoding='utf-8').read(), _g)
    _src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
    _ns = {}; _hs = _src[_src.index('HOUSES = ['):]; _hs = _hs[:_hs.index('\n]') + 2]; exec(_hs, _ns); HOUSES = _ns['HOUSES']
    dg = bpy.context.evaluated_depsgraph_get(); NW = 0
    def _base(o): return o.name.split('.')[0]
    for hid in (3, 7, 10, 17):
        x, y, w, dd, fl, face, nm = HOUSES[hid - 1]; P_ = 'H%02d_' % hid
        root = next((o for o in bpy.data.objects if o.type == 'EMPTY' and o.name.startswith('HOUSE_') and any(ch.name.startswith(P_) for ch in o.children)), None)
        if root is None: print('UPWIN no root', hid, flush=True); continue
        M = root.matrix_world; zc = 4.15
        # 房子本地：正面 −Y、寬 W 沿 X、深 D 沿 Y；山牆 ±X、背牆 +Y
        plan = [((1, 0), (0, 0), 'W2', .95, .85), ((-1, 0), (0, 0), 'W2', .95, .85), ((0, 1), (-.3, 0), 'W6', .95, .85), ((0, 1), (.3, 0), 'W6', .95, .85)]
        for (nx, ny), (fu, _), kd, ww, hh in plan:
            nl = Vector((nx, ny, 0)); n = (M.to_3x3() @ nl).normalized(); n.z = 0; n.normalize()
            lu = Vector((fu * w / 2, 0, zc)) if ny else Vector((0, fu * dd / 2, zc))
            tgt = M @ lu; o_ = tgt + n * 8
            ok, loc, nrm, _, ob, _ = sc.ray_cast(dg, o_, -n, distance=12)
            if not ok or ob is None: print('UPWIN miss', hid, kd, flush=True); continue
            b = _base(ob)
            if not b.startswith(P_) or not any(k in b for k in ('Gable', 'Back')):
                print('UPWIN blocked', hid, kd, b, flush=True); continue
            wall = b.replace('_Plaster', '')
            tw, th = ww + .17, hh + .06; rz = math.atan2(n.y, n.x) + math.pi / 2
            cb = bmesh.new(); bmesh.ops.create_cube(cb, size=1)
            me = bpy.data.meshes.new('upcut'); cb.to_mesh(me); cb.free(); co = bpy.data.objects.new('UPCUT', me); sc.collection.objects.link(co)
            co.location = loc; co.rotation_euler = (0, 0, rz); co.scale = (tw, 1.2, th); co.hide_render = True
            bpy.context.view_layer.update()
            for o in [o for o in bpy.data.objects if o.type == 'MESH' and _base(o) in (wall, wall + '_Plaster')]:
                md = o.modifiers.new('upcut', 'BOOLEAN'); md.object = co; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
                bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
                me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.remove(md); o.data = me2
            bpy.data.objects.remove(co, do_unlink=True)
            wl = loc - n * (.0 if 'Plaster' in b else .0)
            r = build_window(kd, tuple(wl), rz, tw, th, NW % 3 == 0, name=P_ + 'UP%d' % NW); NW += 1
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            print('UPWIN', hid, kd, b, tuple(round(v, 1) for v in loc), flush=True)
    print('UPWIN placed', NW, flush=True)
bpy.context.view_layer.update()
SAVEAS = next((a[7:] for a in AV if a.startswith('saveas=')), 'A1_village_zones')
SHOTS.update({'ES0': ((30, -135, 52), (80, -42, 0), 26), 'ES1': ((47, -73.6, 2.9), (72, -76, 2.2), 24), 'ES2': ((74.6, -69, 3.1), (76, -50, 3.6), 24), 'ES3': ((68.2, -15.6, 3.2), (90, -10, 3.8), 22), 'ES4': ((112, -12, 10.6), (58, -38, 1), 24), 'ES5': ((63.6, -41.2, 3.1), (56.5, -33, 2.5), 20), 'ES6': ((66.2, -11.5, 3.1), (77, -20, 3.2), 24), 'OV1B': ((0, -190, 85), (0, -40, 0), 26)})
if 'east' in AV: exec(compile(open(ZD + 'east_side.py', encoding='utf-8').read(), 'east_side.py', 'exec'))
SHOTS.update({'H1': ((40, -64, 2.9), (20, -32, 4), 24), 'H2': ((22, -33, 1.8), (36, -56, 1.6), 24), 'H3': ((40, -40, 4.5), (28, -52, 0), 24)})
if 'lane' in AV: exec(compile(open(ZD + 'lane.py', encoding='utf-8').read(), 'lane.py', 'exec'))
SHOTS['TOP'] = ((-5, -28, 120), (-5, -27.99, 0), 24)
if 'verge' in AV: exec(compile(open(ZD + 'verge.py', encoding='utf-8').read(), 'verge.py', 'exec'))
SHOTS.update({'GL1': ((1.5, -56, 1.8), (6, -38, 2), 24), 'GL2': ((28.5, -2.5, 1.9), (37, -18, 1.8), 24), 'GL3': ((-25, -3, 1.9), (-38, -5, 2), 24), 'GL4': ((-3, -84, 2.2), (-17, -70, 1.5), 24)})
SHOTS.update({'D_OV1': ((0, -190, 85), (0, -40, 0), 26), 'D_OV2': ((110, 55, 70), (-5, -35, 0), 24), 'D_OV3': ((-125, -45, 55), (0, -35, 0), 24), 'D_E1': ((1, -100, 1.7), (0, -40, 5), 24), 'D_E2': ((15, -106, 1.7), (-3, -80, 2.5), 24), 'D_E3': ((-22, -98, 6), (4, -80, 1), 24), 'D_P1': ((-1.5, -31, 2.9), (0, 0, 8.0), 17), 'D_P2': ((1.5, 22, 2.2), (0, 0, 6.0), 17), 'D_P3': ((21, -4, 2.2), (0, 0, 6.0), 17), 'D_P4': ((-20, 4, 2.2), (0, 0, 6.0), 17), 'D_K1': ((-58, -47, 2.0), (-25, -8, 6), 22), 'D_K2': ((-44.6, -16, 4.0), (-34, -58, -1), 24), 'D_K3': ((-30, -15.5, 1.7), (-46, -19, 1.5), 24), 'D_K4': ((-72, 86, 3.0), (-46, 0, 3), 24), 'D_K5': ((-27, -72, 2.0), (-40, -58, -0.5), 24), 'D_X1': ((0, -74, 1.7), (-3, -140, 3), 22), 'D_X2': ((-6, -178, 3), (0, -60, 8), 24), 'D_X3': ((22, -132, 1.7), (6, -142, 1.5), 24), 'D_H1': ((40, -64, 1.7), (20, -32, 4), 24), 'D_H2': ((22, -33, 1.7), (36, -56, 1.5), 24), 'D_H3': ((40, -40, 4.5), (28, -52, 0), 24), 'D_T1': ((34, -6, 2.0), (55, 3, 1.5), 22), 'D_T2': ((68, 14, 3.0), (45, -2, 1), 24), 'D_A1': ((-5, -60, 1.8), (-25, -70, 1.5), 24), 'D_A2': ((-38, -60, 2.5), (-18, -70, 1), 24), 'D_N1': ((5, 66, 6), (0, -25, 4), 24)})
if 'lawns' in AV: import re; exec(compile(open(ZD + 'lawns.py', encoding='utf-8').read(), 'lawns.py', 'exec'))
if 'plaza2' in AV: exec(compile(open(ZD + 'plaza.py', encoding='utf-8').read(), 'plaza.py', 'exec'))
if 'banks' in AV: import re; exec(compile(open(ZD + 'banks.py', encoding='utf-8').read(), 'banks.py', 'exec'))
if 'market' in AV: import re; exec(compile(open(ZD + 'market_ring.py', encoding='utf-8').read(), 'market_ring.py', 'exec'))
SHOTS.update({'MR1': ((.6, -31.5, 1.8), (0, 0, 4.2), 26), 'MR2': ((8.2, -9.2, 1.7), (14.5, 6, 1.5), 24), 'MR3': ((0, -40, 17), (0, -7, 0), 26), 'MR4': ((1.6, 10.8, 1.75), (-9.5, 11.5, 1.3), 24), 'MR5': ((-1.2, -24.5, 1.7), (3.2, -14, 1.7), 24)})      # 市集鏡頭
if 'creek' in AV: import re, numpy as np; exec(compile(open(ZD + 'creekside.py', encoding='utf-8').read(), 'creekside.py', 'exec'))
if 'entrance' in AV: import re, numpy as np; exec(compile(open(ZD + 'entrance.py', encoding='utf-8').read(), 'entrance.py', 'exec'))
# 12/18 鏡頭移到設計圖的實際位置：K3 對準橋的中線、K1 站到溪邊、H3 避開柚子樹
SHOTS.update({'D_K3': ((-30.0, -12.8, 1.75), (-46.3, -18.0, 1.7), 24), 'D_K1': ((-48.4, -45.6, 1.5), (-33, -14, 3.2), 22), 'D_H3': ((34.2, -44.6, 4.2), (27, -53, 2.0), 22)})
if 'detail2' in AV: import re, numpy as np; exec(compile(open(ZD + 'detail2.py', encoding='utf-8').read(), 'detail2.py', 'exec'))
SHOTS.update({'D_K4': ((-78.6, 77.6, 2.5), (-64.2, 60.5, 1.5), 24), 'D_K4b': ((-79, 71, 2.2), (-67, 69.5, 1.8), 24)})      # K4：站在上游看磨坊、水閘和村子
if 'mill' in AV: import re, numpy as np; exec(compile(open(ZD + 'mill.py', encoding='utf-8').read(), 'mill.py', 'exec'))
SHOTS.update({'D_T2': ((62.5, 10.5, 3.0), (45, -2, 1.2), 22), 'D_N1b': ((4.6, 64.5, 1.8), (3.5, 30, 2.4), 24)})
if 'road3' in AV: import re, numpy as np; exec(compile(open(ZD + 'road3.py', encoding='utf-8').read(), 'road3.py', 'exec'))
SHOTS['D_T2'] = ((66.6, 10.4, 3.2), (46, 1.2, 1.7), 23)
if 'yard3' in AV: import re; exec(compile(open(ZD + 'yard3.py', encoding='utf-8').read(), 'yard3.py', 'exec'))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=A1 + 'village/' + SAVEAS + '.blend', compress=True)
if 'render' in AV:
    cam = bpy.data.objects.new('zone_cam', bpy.data.cameras.new('zone_cam')); sc.collection.objects.link(cam); sc.camera = cam
    sc.cycles.transparent_max_bounces = 48; sc.cycles.samples = 64; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    try:
        pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
        for x in pf.devices: x.use = x.type == 'OPTIX'      # 只用顯示卡；CPU 一起開會多建一份 Embree BVH，記憶體翻倍
        print('DEV', [(x.name, x.type, x.use) for x in pf.devices], flush=True)
        sc.cycles.device = 'GPU'
    except Exception as e: print(e)
    only = next((a[5:].split(',') for a in AV if a.startswith('only=')), list(SHOTS))
    # 省記憶體：打包在檔案裡的貼圖寫到硬碟快取（同內容只留一份），Cycles 直接讀檔、重複的只載一次；只影響算圖
    import hashlib; TC = 'D:/chengtian/4-素材與快取/a1-scene/zones/texcache/'; os.makedirs(TC, exist_ok=True); npk = 0; uq = set()
    for im in list(bpy.data.images):
        if not im.packed_file or im.source != 'FILE' or not im.users or len(im.packed_files) > 1: continue
        dt = im.packed_file.data; h_ = hashlib.md5(dt).hexdigest(); ex = '.png' if dt[:4] == b'\x89PNG' else '.jpg' if dt[:2] == b'\xff\xd8' else '.exr' if dt[:4] == b'\x76\x2f\x31\x01' else os.path.splitext(im.filepath)[1] or '.png'; fp = TC + h_ + ex
        if not os.path.exists(fp): open(fp, 'wb').write(dt)
        im.unpack(method='REMOVE'); im.filepath = fp; npk += 1; uq.add(h_)
    print('TEX unpacked', npk, 'unique', len(uq), 'all images', len(bpy.data.images), flush=True)
    # 縮小版貼圖：先在硬碟縮好再讀，記憶體不會載入 4K 原圖（near 旗標 = 2048，給近拍）；只影響算圖，不存檔
    if 'fulltex' not in AV:
        import json, subprocess; MX = 2048 if 'near' in AV else 1024; SC = TC[:-1] + f'_{MX}/'; os.makedirs(SC, exist_ok=True); jb = []; im_ = []
        for im in bpy.data.images:
            if im.source != 'FILE' or not im.users or im.packed_file: continue
            fp = os.path.normpath(bpy.path.abspath(im.filepath, library=im.library)); ex = os.path.splitext(fp)[1].lower()
            if ex not in ('.png', '.jpg', '.jpeg', '.tga', '.tif', '.tiff', '.webp') or not os.path.exists(fp): continue
            dst = SC + hashlib.md5((fp + str(os.path.getmtime(fp))).encode()).hexdigest() + ('.jpg' if ex in ('.jpg', '.jpeg') else '.png'); jb.append((fp, dst, MX)); im_.append((im, dst))
        jf = SC + 'list.json'; json.dump(jb, open(jf, 'w', encoding='utf-8')); r_ = subprocess.run(['python', ZD + 'shrink.py', jf], capture_output=True, text=True); print(r_.stdout[-600:], r_.stderr[-400:], flush=True); ns_ = 0
        for im, dst in im_:
            if os.path.exists(dst): cs = im.colorspace_settings.name; am = im.alpha_mode; im.filepath = dst; im.colorspace_settings.name = cs; im.alpha_mode = am; ns_ += 1
        print('TEX small', ns_, '/', len(im_), 'other', sum(1 for i in bpy.data.images if i.users and i.source == 'FILE') - len(im_), flush=True)
    if 'half' in AV: sc.cycles.samples = 40; sc.render.resolution_x, sc.render.resolution_y = 1120, 630
    if 'tex1k' in AV:      # 大遠景：貼圖最大 1024，只影響算圖
        sc.render.use_simplify = True; sc.render.simplify_subdivision_render = 6; print('TEX options', [i.identifier for i in sc.cycles.bl_rna.properties['texture_limit_render'].enum_items], flush=True); sc.cycles.texture_limit_render = '1024'
    # 省記憶體：每個鏡頭只算看得到的 + 30 m 內的（影子），太小看不見的也不算；只影響算圖，不存檔
    bpy.context.view_layer.update(); CU = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.hide_render: bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; c_ = sum(bb, Vector()) / 8; CU.append((o, c_, max((b - c_).length for b in bb)))
    def cull(loc, tg, ln):
        L_ = Vector(loc); f_ = (Vector(tg) - L_).normalized(); half = math.atan(18 / ln * 1.15) + .10; n_ = 0
        for o, c_, r_ in CU:
            d = (c_ - L_).length; keep = r_ > 60 or (d - r_ < 30 and (r_ > .25 or d < 45)) or (f_.angle(c_ - L_, 0) - math.asin(min(1, r_ / max(d, .01))) < half and r_ / d > (.0012 if d < 40 else .0035)); o.hide_render = not keep; n_ += not keep
        print('CULL', n_, '/', len(CU), flush=True)
    for k in only:
        loc, tg, ln = SHOTS[k]; cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.type = 'ORTHO' if k == 'TOP' else 'PERSP'; cam.data.ortho_scale = 150; cam.data.clip_end = 3000
        if k != 'TOP' and 'nocull' not in AV: cull(loc, tg, ln)
        sc.render.filepath = ZD + f'vz_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZONES DONE')
