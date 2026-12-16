# A1 青溪村 總平面＋多角度方塊模型（11/30，照 D2 古樹林做法：先設計每個看過去的場景，再擺放）
#   blender -b --factory-startup -P a1_plan.py -- [only=E1,K1] [quick] [notop]
#   座標：x 東、y 北，公尺。老樟樹在 (0,0)（跟 camphor.py 同一套座標）
import bpy, bmesh, sys, math, random, json, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
ONLY = next((a[5:].split(',') for a in argv if a.startswith('only=')), None)
S_ = 'D:/chengtian/4-素材與快取/bark-sample/'
OUT = S_ + 'a1plan/'
os.makedirs(OUT, exist_ok=True)
R = random.Random(11)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# ---------------- 平面配置（所有角度都照這個） ----------------
# 11/30 z1nnz「河從哪裡來的也要設計，不要憑空出現」：
#   源頭＝西北山上 D4 苔石古祠的泉 → D3 上游溪谷 → A3 水磨坊（本圖左上角看得到）→ 流過青溪村西側（村名由來）
#   → 村西南一道石堰分出水渠，穿過官道小石板橋灌東南稻田 → 主溪轉往西南，流到 A5 河灣渡口
CREEK = [(-118, 155), (-96, 112), (-78, 75), (-62, 42), (-51, 10), (-46, -20), (-40, -50), (-34, -80), (-42, -110), (-62, -140), (-95, -175), (-135, -208)]
CHANNEL = [(-37, -64), (-30, -90), (-20, -102), (0, -104), (16, -106)]   # 灌溉水渠（石堰分水）
WEIR = (-37.5, -62)
SLAB_BRIDGE = (2.5, -104)
MILL = (-61, 70)
ROAD_MAIN = [(0, -22), (1, -44), (-2, -64), (0, -82), (3, -100), (1, -124), (-4, -150), (-7, -200)]   # 廣場→村口石燈→官道
LANE_HOME = [(14, -20), (24, -33), (33, -47), (37, -63), (28, -77), (6, -80)]                          # 民居巷（東南，繞回村口）
PATH_WEST = [(-21, -6), (-33, -13), (-46.3, -18), (-58, -21), (-75, -24)]                           # 往溪、過石拱橋
PATH_EAST = [(21, -3), (38, -1)]                                                                    # 往演武場
PATH_NORTH = [(4, 16), (6, 40), (4, 70)]
PATH_HERB = [(-2, -64), (-16, -66), (-24, -70)]
BRIDGE = (-46.3, -18)
LAMPS = [(-2.6, -82), (2.6, -82), (-3.0, -125), (3.0, -125)]
PLAZA_C, PLAZA_R = (0, -6), 24
YARD_C, YARD_R = (52, 0), 13
HERB = (-20, -56, 18, 12)          # 藥田：中心 x,y、寬、深
ALCH = (-21, -78)                  # 煉丹房
PAVILION = (9, -140)               # 茶亭
PAV2 = (-43, 30)                   # 溪邊涼亭
WILLOWS = [(-59, -46), (-56, -6), (-39, -42), (-66, 27), (-50, -62)]

# 房子：x, y, 寬, 深, 層數, 面向點（正面朝向）, 名稱
HOUSES = [   # 12/01 落點定案（a1-scene/placement_solve.py 算出、A1_落點總圖.png）
    (-24.02, -17.2, 8, 6, 1, (0, -6), '廣場西南 店屋'),
    (-16.01, -26.49, 7, 5, 1, (0, -6), '廣場西 小屋'),
    (-20.59, 10.68, 9, 6, 2, (0, -6), '樹後 兩層店住'),
    (-9.68, 19.21, 10, 7, 1, (0, -6), '樹後 L 院'),
    (13.65, 16.71, 8, 6, 1, (0, -6), '廣場東北 老夫婦'),
    (23.4, 6.44, 9, 6, 1, (0, -6), '廣場東 茶屋'),
    (24.02, -17.2, 8, 6, 2, (0, -6), '廣場東南 陶器店'),
    (18.17, -37.25, 8, 6, 1, (24.23, -33.36), '巷1'),
    (32.85, -34.38, 7, 5, 1, (27.22, -38.0), '巷2'),
    (27.07, -52.98, 9, 6, 2, (34.06, -51.23), '巷3'),
    (41.4, -50.9, 8, 6, 1, (34.41, -52.65), '巷4'),
    (25.16, -68.1, 8, 6, 1, (31.22, -71.99), '巷5'),
    (43.98, -61.25, 7, 6, 1, (37.0, -63.0), '巷6 半塌'),
    (-6.13, -93.3, 8, 6, 1, (1.67, -92), '村口左 菜園戶'),
    (9.04, -88.2, 9, 6, 1, (1.25, -89.5), '村口右 雜貨鋪'),
    (-1.61, 50.49, 8, 6, 1, (5.27, 50.95), '村北1'),
    (12.48, 46.5, 9, 6, 2, (5.6, 46.04), '村北2'),
    (-29.5, -34, 7, 5, 1, (-45, -34), '橋東 洗衣戶'),
    (-65.71, -28.96, 7, 5, 1, (-66.84, -22.56), '溪西 獵戶'),
    (-63, 4, 8, 6, 1, (-50, 2), '溪西 漁戶'),
    (-7.26, -45.83, 8, 6, 1, (0.55, -47), '路西1'),
    (-6.8, -35.34, 7, 5, 1, (0.59, -35), '路西2'),
    (7.46, -54.17, 8, 6, 1, (-0.35, -53), '路東1'),
    (5.8, -67.18, 7, 5, 1, (-1.56, -68), '路東2'),
    (36, 20, 8, 6, 1, (22, 8), '東北 院子'),
    (-27, -44, 7, 5, 1, (-22, -56), '藥田北 藥農'),
]
FOOTPATHS = [[[-33.0, -34.0], [-24.15, -29.53], [-18.3, -21.53]], [[-59.05, 3.39], [-58.86, -8.89], [-53.11, -19.75]], [[32.96, 17.4], [25.13, 14.25], [19.57, 7.89]], [[-25.65, -47.23], [-16.66, -38.36], [-12.68, -26.38]]]   # 遠的房子門口小路
# 攤位：廣場南半與兩側
STALLS = [(-7, -24), (-12, -21), (-16, -16), (6, -24), (11, -21), (15, -16), (-19, -9), (18, -7), (-18, 6), (17, 8),
          (-5, -30), (4, -30)]
BENCHES = [(a, 11.6) for a in (200, 235, 305, 340, 25, 65, 115, 155)]   # 角度、半徑（台基外圈）

# (代號, 組, 位置, 看向, 焦距, 說明)
VIEWS = [
    ('OV1', '1 鳥瞰', (0, -190, 85), (0, -40, 0), 26, '從官道上空往北看整村'),
    ('OV2', '1 鳥瞰', (110, 55, 70), (-5, -35, 0), 24, '從東北上空'),
    ('OV3', '1 鳥瞰', (-125, -45, 55), (0, -35, 0), 24, '從溪西上空'),
    ('E1', '2 村口', (1, -100, 1.7), (0, -40, 5), 24, '概念圖 2：村口石燈往村裡看'),
    ('E2', '2 村口', (15, -106, 1.7), (-3, -80, 2.5), 24, '村口右側菜園旁看石燈和路'),
    ('E3', '2 村口', (-22, -98, 6), (4, -80, 1), 24, '村口左上，看到藥田和煉丹房'),
    ('P1', '3 廣場', (-1.5, -31, 2.9), (0, 0, 8.0), 17, '概念圖 3：從南看老樟樹'),
    ('P2', '3 廣場', (1.5, 22, 2.2), (0, 0, 6.0), 17, '從北看回來'),
    ('P3', '3 廣場', (21, -4, 2.2), (0, 0, 6.0), 17, '從東'),
    ('P4', '3 廣場', (-20, 4, 2.2), (0, 0, 6.0), 17, '從西'),
    ('K1', '4 溪邊', (-58, -47, 2.0), (-25, -8, 6), 22, '概念圖 4：溪西岸回望拱橋與村子'),
    ('K2', '4 溪邊', (-44.6, -16, 4.0), (-34, -58, -1), 24, '站在橋上看溪往下游'),
    ('K3', '4 溪邊', (-30, -15.5, 1.7), (-46, -19, 1.5), 24, '從村裡走向石拱橋'),
    ('K4', '4 溪邊', (-72, 86, 3.0), (-46, 0, 3), 24, '上游水磨坊旁，看溪流進村'),
    ('K5', '4 溪邊', (-27, -72, 2.0), (-40, -58, -.5), 24, '石堰分水、水渠出口'),
    ('X1', '5 出口', (0, -74, 1.7), (-3, -140, 3), 22, '概念圖 5：出村往官道'),
    ('X2', '5 出口', (-6, -178, 3), (0, -60, 8), 24, '從官道回望村子和老樟樹'),
    ('X3', '5 出口', (22, -132, 1.7), (6, -142, 1.5), 24, '稻田旁看茶亭'),
    ('H1', '6 民居巷', (40, -64, 1.7), (20, -32, 4), 24, '概念圖 6：民居巷往廣場看'),
    ('H2', '6 民居巷', (22, -33, 1.7), (36, -56, 1.5), 24, '巷口往巷子裡看'),
    ('H3', '6 民居巷', (40, -40, 4.5), (28, -52, 0), 24, '越過院牆看院子'),
    ('T1', '7 演武場', (34, -6, 2.0), (55, 3, 1.5), 22, '從廣場東路進演武場'),
    ('T2', '7 演武場', (68, 14, 3.0), (45, -2, 1), 24, '演武場另一頭往村子看'),
    ('A1', '8 藥田煉丹', (-5, -60, 1.8), (-25, -70, 1.5), 24, '從大路看藥田與煉丹房'),
    ('A2', '8 藥田煉丹', (-38, -60, 2.5), (-18, -70, 1), 24, '從溪邊看藥田'),
    ('N1', '9 村北', (5, 66, 6), (0, -25, 4), 24, '村北往南看整村層次'),
]
VIEWS_PRE = [v for v in VIEWS if not v[0].startswith('OV')]

# ---------------- 地形 ----------------
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def poly_d(px, py, P):
    return min(seg_d(px, py, P[i], P[i + 1]) for i in range(len(P) - 1))


def sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def gh(x, y):
    h = 1.4 * sstep(28, 48, x) * (1 - sstep(70, 90, abs(y)))          # 東側緩升到演武場
    h += 6 * sstep(110, 200, math.hypot(x, y + 40))                    # 外圍起坡
    d = poly_d(x, y, CREEK)
    h -= 1.9 * (1 - sstep(3, 9, d)) if os.environ.get('A1_REAL') != '1' else 1.9 * (1 - sstep(4.7, 6.2, d))   # 溪谷（真村子：砌石岸，岸邊陡）
    h -= .5 * (1 - sstep(.6, 1.6, poly_d(x, y, CHANNEL)))              # 水渠
    return h


def mat(name, col, rough=.85):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    return m


def obj_from_bm(bm, name, m):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.data.materials.append(m)
    return o


# 地面網格：顏色由頂點色決定（草地／石板廣場／路／溪床）
N, SZ = 260, 520
bm = bmesh.new()
cl = bm.loops.layers.color.new('Col')
vs = [[bm.verts.new(((i / N - .5) * SZ, (j / N - .5) * SZ - 40, 0)) for i in range(N + 1)] for j in range(N + 1)]
for row in vs:
    for v in row:
        v.co.z = gh(v.co.x, v.co.y)
for j in range(N):
    for i in range(N):
        bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))


def ground_col(x, y):
    if math.hypot(x - PLAZA_C[0], y - PLAZA_C[1]) < PLAZA_R:
        return (.42, .38, .32)
    if poly_d(x, y, CREEK) < 4.5:
        return (.30, .28, .22)
    if poly_d(x, y, CHANNEL) < 1.1:
        return (.36, .34, .30)
    for P, w, c in ((ROAD_MAIN, 2.4, (.48, .44, .36)), (LANE_HOME, 1.7, (.45, .38, .28)), (PATH_WEST, 1.5, (.45, .38, .28)),
                    (PATH_EAST, 1.8, (.45, .38, .28)), (PATH_NORTH, 1.4, (.45, .38, .28)), (PATH_HERB, 1.1, (.45, .38, .28))) + tuple((fp_, .8, (.44, .38, .29)) for fp_ in FOOTPATHS):
        if poly_d(x, y, P) < w:
            return c
    if math.hypot(x - YARD_C[0], y - YARD_C[1]) < YARD_R:
        return (.50, .40, .28)
    n = .5 + .5 * math.sin(x * .13 + math.cos(y * .11) * 2)
    return (.20 + .05 * n, .27 + .04 * n, .12)


for f in bm.faces:
    for l in f.loops:
        l[cl] = (*ground_col(l.vert.co.x, l.vert.co.y), 1)
gm = bpy.data.materials.new('Ground'); gm.use_nodes = True
_b = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_a = gm.node_tree.nodes.new('ShaderNodeVertexColor'); _a.layer_name = 'Col'
gm.node_tree.links.new(_a.outputs['Color'], _b.inputs['Base Color']); _b.inputs['Roughness'].default_value = .95
obj_from_bm(bm, 'Ground', gm)

# 溪水
bm = bmesh.new()
pts = []
for i in range(len(CREEK) - 1):
    for t in range(8):
        a, b = Vector(CREEK[i]), Vector(CREEK[i + 1])
        pts.append(a.lerp(b, t / 8))
pts.append(Vector(CREEK[-1]))
row = []
for k, p in enumerate(pts):
    q = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
    nrm = Vector((-q.y, q.x)).normalized() * 4.6
    wz = gh(p.x, p.y) + (.6 if os.environ.get('A1_REAL') != '1' else 1.05)
    row.append((bm.verts.new((p.x + nrm.x, p.y + nrm.y, wz)), bm.verts.new((p.x - nrm.x, p.y - nrm.y, wz))))
for k in range(len(row) - 1):
    bm.faces.new((row[k][0], row[k][1], row[k + 1][1], row[k + 1][0]))
obj_from_bm(bm, 'Creek', mat('Water', (.10, .28, .30), .05))


def box(name, x, y, z, sx, sy, sz, m, rot=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + sz / 2))
    o = bpy.context.object; o.name = name
    o.scale = (sx, sy, sz); o.rotation_euler.z = rot
    o.data.materials.append(m)
    return o


def cyl(name, x, y, z, r, h, m, v=16, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=(x, y, z + h / 2))
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=h, location=(x, y, z + h / 2))
    o = bpy.context.object; o.name = name
    o.data.materials.append(m)
    return o


M_WALL, M_ROOF, M_BASE = mat('Wall', (.78, .74, .66)), mat('Roof', (.13, .13, .14)), mat('Stone', (.46, .44, .40))
M_WOOD, M_DOOR = mat('Wood', (.30, .20, .12)), mat('Door', (.16, .10, .06))
M_LEAF, M_BAMB, M_WIL = mat('Leaf', (.22, .30, .10)), mat('Bamboo', (.30, .40, .14)), mat('Willow', (.40, .46, .16))
CLOTH = [mat(f'Cloth{i}', c) for i, c in enumerate(((.75, .68, .52), (.55, .25, .20), (.30, .35, .55), (.70, .60, .40), (.45, .30, .40), (.62, .55, .45)))]


def house(x, y, w, d, st, face, tag):
    z0 = gh(x, y) - .2
    rot = math.atan2(face[1] - y, face[0] - x) + math.pi / 2   # 本地 -Y 是正面
    h = 3.2 if st == 1 else 6.0
    box('H_base', x, y, z0, w + .4, d + .4, .6, M_BASE, rot)
    box('H_wall', x, y, z0 + .6, w, d, h - .6, M_WALL, rot)
    # 門（正面中間）
    fx, fy = math.sin(rot) * (d / 2 + .02), -math.cos(rot) * (d / 2 + .02)
    box('H_door', x + fx, y + fy, z0 + .6, 1.4, .1, 2.1, M_DOOR, rot)
    # 人字屋頂
    bm = bmesh.new()
    ov, rh = .7, 2.3
    hw, hd = w / 2 + ov, d / 2 + ov
    v = [bm.verts.new(c) for c in ((-hw, -hd, 0), (hw, -hd, 0), (hw, 0, rh), (-hw, 0, rh), (-hw, hd, 0), (hw, hd, 0))]
    bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[3], v[2], v[5], v[4]))
    bm.faces.new((v[0], v[3], v[4])); bm.faces.new((v[1], v[5], v[2]))
    o = obj_from_bm(bm, 'H_roof', M_ROOF)
    o.location = (x, y, z0 + h); o.rotation_euler.z = rot


REAL = os.environ.get('A1_REAL') == '1'   # 12/01：組真村子時，方塊房子、方塊橋、方塊柳樹都不放（換真模型）
for hs in HOUSES:
    if not REAL:
        house(*hs)

# 煉丹房：小屋＋煙囪＋曬藥架
if not REAL:
    house(ALCH[0], ALCH[1], 7, 5, 1, (-16, -66), '煉丹房')
if not REAL:
    box('Chimney', ALCH[0] + 2, ALCH[1] + 1, gh(*ALCH), 1.0, 1.0, 6.5, M_BASE)
for k in (range(4) if not REAL else []):
    box('DryRack', ALCH[0] + 6 + k * 1.6, ALCH[1] - 3, gh(*ALCH), 1.2, .6, 1.4, M_WOOD)
# 藥田
hx, hy, hw, hd = HERB
for k in range(7):
    box('HerbRow', hx, hy - hd / 2 + 1 + k * (hd - 2) / 6, gh(hx, hy) - .1, hw - 2, .9, .45, mat('Herb', (.30, .42, .14) if k % 3 else (.45, .35, .55)))
for k in range(int(hw * 2 + hd * 2) // 2):
    t = k * 2
    if t < hw:
        px, py = hx - hw / 2 + t, hy - hd / 2
    elif t < hw + hd:
        px, py = hx + hw / 2, hy - hd / 2 + t - hw
    elif t < 2 * hw + hd:
        px, py = hx + hw / 2 - (t - hw - hd), hy + hd / 2
    else:
        px, py = hx - hw / 2, hy + hd / 2 - (t - 2 * hw - hd)
    box('Fence', px, py, gh(px, py), .12, .12, 1.1, M_BAMB)
# 菜圃（院子旁）
for (vx, vy) in ((-12, -84), (20, -98), (21, -44), (52, -55), (-7, 43)):
    box('VegPlot', vx, vy, gh(vx, vy) - .1, 5, 3.5, .35, mat('Veg', (.28, .45, .16)))

# 台基、石階、石椅（廣場核心）
cyl('Platform', 0, 0, -.1, 9.5, .9, M_BASE, 48)
for s in range(4):
    box('StepS', 0, -9.5 - .2 - s * .4, -.1, 4.2, .4, .8 - s * .2, M_BASE)
    if s < 3:
        box('StepN', 0, 9.5 + .2 + s * .4, -.1, 2.4, .4, .8 - s * .25, M_BASE)
for a, r in BENCHES:
    bx, by = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    box('Bench', bx, by, 0, 2.2, .55, .45, M_BASE, math.radians(a) + math.pi / 2)

# 老樟樹（遊戲版 GT02 v003 LOD0）
TREE_GLB = S_ + 'GT02_out/GT02_ElderCamphor_v003.glb'
if os.path.exists(TREE_GLB):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=TREE_GLB)
    for o in set(bpy.data.objects) - before:
        if any(k in o.name for k in ('LOD1', 'LOD2', 'UCX')):
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            o.location.z += .8   # 樹坐在 0.8 m 台基上
    print('TREE OK')

# 攤位
for k, (x, y) in enumerate(STALLS):
    rot = math.atan2(-y, -x) + math.pi / 2
    z = gh(x, y)
    c, s_ = math.cos(rot), math.sin(rot)
    for dx, dy in ((-1.2, -.8), (1.2, -.8), (-1.2, .8), (1.2, .8)):
        box('StallPole', x + dx * c - dy * s_, y + dx * s_ + dy * c, z, .1, .1, 2.4, M_WOOD)
    box('StallTable', x, y, z + .75, 2.3, 1.3, .1, M_WOOD, rot)
    box('StallGoods', x, y, z + .85, 2.0, 1.0, .25, CLOTH[(k + 3) % 6], rot)
    o = box('StallRoof', x, y, z + 2.4, 2.9, 2.0, .05, CLOTH[k % 6], rot); o.rotation_euler.x = .18
    box('Sack', x + 1.6 * c, y + 1.6 * s_, z, .5, .5, .6, CLOTH[0])

# 石拱橋
ang = math.atan2(PATH_WEST[3][1] - PATH_WEST[1][1], PATH_WEST[3][0] - PATH_WEST[1][0])
for k in (range(13) if not REAL else []):
    t = (k - 6) / 6
    px, py = BRIDGE[0] + math.cos(ang) * t * 7, BRIDGE[1] + math.sin(ang) * t * 7
    zz = -.3 + 2.4 * (1 - t * t)
    box('Bridge', px, py, zz, 1.25, 3.0, .45, M_BASE, ang + math.pi / 2)
    if abs(t) < .9:
        for sd in (-1.4, 1.4):
            box('BridgeRail', px - math.sin(ang) * sd, py + math.cos(ang) * sd, zz + .45, 1.2, .2, .8, M_WOOD, ang + math.pi / 2)
# 溪邊洗衣木平台、踏板
box('Dock', -40.5, -34, -1.1, 3, 1.6, .9, M_WOOD, .3)
box('SteppingPlank', -59, 35, -1.2, 6, 1.0, .9, M_WOOD, .3)
# 水渠水面、石堰、官道小石板橋
bm = bmesh.new(); rw = []
for k in range(len(CHANNEL)):
    p = Vector(CHANNEL[k]); q = Vector(CHANNEL[min(k + 1, len(CHANNEL) - 1)]) - Vector(CHANNEL[max(k - 1, 0)])
    nn = Vector((-q.y, q.x)).normalized() * .7
    zz = gh(*CHANNEL[k]) + .25
    rw.append((bm.verts.new((p.x + nn.x, p.y + nn.y, zz)), bm.verts.new((p.x - nn.x, p.y - nn.y, zz))))
for k in range(len(rw) - 1):
    bm.faces.new((rw[k][0], rw[k][1], rw[k + 1][1], rw[k + 1][0]))
obj_from_bm(bm, 'Channel', mat('Water', (.10, .28, .30), .05))
box('Weir', WEIR[0], WEIR[1], -1.6, 10, 1.2, .9, M_BASE, math.radians(-20))
box('SlabBridge', SLAB_BRIDGE[0], SLAB_BRIDGE[1], gh(*SLAB_BRIDGE) + .05, 5, 2.0, .25, M_BASE)
# 上游水磨坊（屬 A3，本圖左上角）
house(MILL[0], MILL[1], 8, 6, 1, (-72, 66), '水磨坊')
cyl('WaterWheel', MILL[0] - 6.5, MILL[1] - 1, -1.0, 2.6, .6, M_WOOD, 20).rotation_euler = (0, math.pi / 2, .35)

# 石燈
for (lx, ly) in LAMPS:
    box('Lamp', lx, ly, gh(lx, ly), .6, .6, 1.6, M_BASE)
    box('LampHead', lx, ly, gh(lx, ly) + 1.6, .55, .55, .5, mat('LampGlow', (1, .75, .4)))
    box('LampCap', lx, ly, gh(lx, ly) + 2.1, .9, .9, .25, M_ROOF)

# 涼亭（茶亭、溪邊亭）
for (px, py) in (PAVILION, PAV2):
    z = gh(px, py)
    for a in range(6):
        aa = a * math.pi / 3
        cyl('PavPost', px + 1.9 * math.cos(aa), py + 1.9 * math.sin(aa), z, .12, 2.6, M_WOOD, 8)
    cyl('PavRoof', px, py, z + 2.6, 2.9, 1.6, M_ROOF, 6, .1)
    cyl('PavBase', px, py, z - .2, 2.4, .4, M_BASE, 6)

# 演武場：圍欄、木樁、兵器架、遮陽棚、旗桿
z = gh(*YARD_C)
for k in range(48):
    a = k / 48 * 2 * math.pi
    if abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) < .25:
        continue   # 西側開口
    box('YardFence', YARD_C[0] + YARD_R * math.cos(a), YARD_C[1] + YARD_R * math.sin(a), z, .15, .15, 1.2, M_WOOD)
for k in range(6):
    a = k / 6 * 2 * math.pi
    cyl('Post', YARD_C[0] + 6 * math.cos(a), YARD_C[1] + 6 * math.sin(a), z, .2, 1.8, M_WOOD, 10)
box('WeaponRack', YARD_C[0] + 9, YARD_C[1] + 6, z, 2.5, .5, 1.8, M_WOOD, .6)
box('YardShelter', YARD_C[0] + 3, YARD_C[1] + 10.5, z + 2.6, 6, 3.5, .15, M_ROOF)
cyl('Flag', YARD_C[0] - 8, YARD_C[1] + 8, z, .1, 7, M_WOOD, 8)
box('FlagCloth', YARD_C[0] - 7.2, YARD_C[1] + 8, z + 5.2, 1.6, .05, 1.2, CLOTH[1])

# 稻田（官道東側梯田）
for k in range(10):
    rx, ry = 22 + (k % 3) * 15, -105 - (k // 3) * 16
    box('Rice', rx, ry, gh(rx, ry) - .2, 13.5, 14.5, .4, mat('Rice', (.55, .55, .18)))

# 柳樹
for (wx, wy) in (WILLOWS if not REAL else []):
    z = gh(wx, wy)
    cyl('WilTrunk', wx, wy, z, .45, 5, M_WOOD, 10)
    cyl('WilCrown', wx, wy, z + 2.5, 4.2, 6.5, M_WIL, 14, 2.2)


# 竹林、外圍樹（村外一圈，不進廣場）
def bamboo_clump(x, y):
    z = gh(x, y)
    for _ in range(9):
        cyl('Bamboo', x + R.uniform(-1.5, 1.5), y + R.uniform(-1.5, 1.5), z, .09, R.uniform(7, 11), M_BAMB, 6)
    cyl('BambooTop', x, y, z + 5, 2.6, 6, M_BAMB, 10, .6)


for _ in range(70):
    a = R.uniform(0, 2 * math.pi); r = R.uniform(70, 105)
    x, y = r * math.cos(a), r * math.sin(a) - 25
    if poly_d(x, y, CREEK) < 9 or poly_d(x, y, ROAD_MAIN) < 6 or y < -95:
        continue
    bamboo_clump(x, y)
for _ in range(25):   # 房子後面零星竹叢
    hs = R.choice(HOUSES)
    a = math.atan2(hs[1] - hs[5][1], hs[0] - hs[5][0])
    bamboo_clump(hs[0] + 8 * math.cos(a) + R.uniform(-3, 3), hs[1] + 8 * math.sin(a) + R.uniform(-3, 3))
for _ in range(120):
    a = R.uniform(0, 2 * math.pi); r = R.uniform(115, 200)
    x, y = r * math.cos(a), r * math.sin(a) - 40
    if poly_d(x, y, CREEK) < 10 or poly_d(x, y, ROAD_MAIN) < 8:
        continue
    z = gh(x, y); s = R.uniform(.8, 1.3)
    cyl('TTrunk', x, y, z, .4 * s, 6 * s, M_WOOD, 8)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=5 * s, location=(x, y, z + 8 * s))
    bpy.context.object.data.materials.append(M_LEAF)
# 遠山
for k in range(16):
    a = k / 16 * 2 * math.pi + R.uniform(-.1, .1)
    r = R.uniform(420, 600)
    cyl('Mountain', r * math.cos(a), r * math.sin(a) - 40, -5, R.uniform(120, 200), R.uniform(90, 220), mat('Mtn', (.38, .45, .42)), 7, R.uniform(5, 30))

# 鏡頭前 30 m 內、視線 5 m 內的竹子和樹拿掉（擋住看不到設計）
_VEG = ('Bamboo', 'TTrunk', 'Icosphere', 'WilTrunk', 'WilCrown')
_CAMS = [(Vector(v[2][:2]), Vector(v[3][:2])) for v in VIEWS_PRE]
_rm = 0
for o in list(bpy.data.objects):
    if not o.name.startswith(_VEG):
        continue
    p = o.location.xy
    for c, t in _CAMS:
        e = c + (t - c).normalized() * 30
        if seg_d(p.x, p.y, tuple(c), tuple(e)) < 5.5:
            bpy.data.objects.remove(o, do_unlink=True); _rm += 1
            break
print('VEG REMOVED', _rm)

# ---------------- 光：金黃午後斜陽 ----------------
bpy.ops.object.light_add(type='SUN')
sun = bpy.context.object
sun.data.energy = 4.0; sun.data.color = (1.0, .86, .66); sun.data.angle = math.radians(2)
sun.rotation_euler = (math.radians(62), 0, math.radians(35))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (.55, .66, .80, 1); bg.inputs['Strength'].default_value = 1.1
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices:
        d.use = True
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU?', e)
sc.cycles.samples = 16 if QUICK else 48
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.render.film_transparent = False

# ---------------- 相機：每張概念圖一組多角度 ----------------
# (代號, 組, 位置, 看向, 焦距, 說明)


def shot(n, loc, tgt, lens, res=(1536, 1024), ortho=None):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.data.lens = lens
    c.data.clip_end = 3000
    if ortho:
        c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = OUT + f'A1_plan_{n}.png'
    bpy.ops.render.render(write_still=True)


# 存配置給標註圖用
TOP_C, TOP_S = (-12, -45), 340
json.dump({'TOP_C': TOP_C, 'TOP_S': TOP_S, 'HOUSES': [[h[0], h[1], h[6]] for h in HOUSES],
           'VIEWS': [[v[0], v[1], v[2], v[3], v[5]] for v in VIEWS],
           'ZONES': [['老樟樹廣場', 0, -6], ['村口石燈', 0, -82], ['民居巷', 32, -52], ['演武場', 52, 0], ['藥田', -20, -56],
                     ['煉丹房', -28, -76], ['石拱橋', -44.6, -18], ['青溪（往上游）', -70, 50], ['上游：水磨坊 A3 → D3 溪谷 → D4 泉源', -110, 120], ['石堰分水', -37.5, -62], ['水渠→灌稻田', -14, -100], ['下游→ A5 河灣渡口', -110, -185], ['往官道', -5, -175], ['茶亭', 9, -140],
                     ['稻田', 37, -125], ['溪邊涼亭', -58, 24], ['竹林', 30, 70]]},
          open(OUT + 'A1_plan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if 'notop' not in argv and (not ONLY or 'TOP' in ONLY):
    shot('TOP', (TOP_C[0], TOP_C[1], 400), (TOP_C[0], TOP_C[1] + .01, 0), 50, (2048, 2048), TOP_S)
for v in VIEWS:
    if ONLY and v[0] not in ONLY:
        continue
    shot(v[0], v[2], v[3], v[4])
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + 'A1_plan.blend')
print('A1 PLAN DONE')
