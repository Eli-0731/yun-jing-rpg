# 12/08 故事地點擺進村子（使用者：「你看着放就好」）：ST01 土地祠、ST02 陣基石台、ST03 村口三燈柱、ST04 村東竹屋、ST05 村尾舊宅後院（H16 背面）
#   blender -b village/A1_village.blend -P village_story.py -- [save] [render]
#   save → village/A1_village_story.blend（不覆蓋 A1_village.blend）；render → story/place_<site>.png
import bpy, bmesh, sys, math, random, os
from mathutils import Vector, Matrix
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'; ST = A1 + 'story/'; AV = sys.argv
src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
a = src.index('# ---------------- 平面配置'); b = src.index('def mat(name')
os.environ['A1_REAL'] = '1'; G = {'math': math, 'os': os}; exec(src[a:b], G); gh = G['gh']
sc = bpy.context.scene; R = random.Random(1208)
SKIP = ('Ground', 'Bed', 'REF_', 'Cylinder', 'Camera', 'Sun')


def ray(x, y, want=None, z0=200):
    """往下打，跳過霧和看不見的東西；want＝只要名字開頭是這些的"""
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector((x, y, z0))
    for _ in range(40):
        ok, loc, n, i, ob, m = sc.ray_cast(dg, o, Vector((0, 0, -1)))
        if not ok: return None, None
        if ob.name.startswith('Haze') or ob.hide_render or (want and not ob.name.startswith(want)): o = loc - Vector((0, 0, .002)); continue
        return loc.z, ob.name
    return None, None


def place(path, tag, loc, rz, keep_lights=()):
    with bpy.data.libraries.load(path, link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects if not any(k in n for k in SKIP) and (not n.startswith(('Light', 'Point')) or n in keep_lights)]
    root = bpy.data.objects.new(tag, None); sc.collection.objects.link(root); n = 0; obs = []
    for o in d_.objects:
        if o is None or (o.type == 'LIGHT' and o.name not in keep_lights): continue
        if o.type not in ('MESH', 'CURVE', 'EMPTY', 'LIGHT'): continue
        sc.collection.objects.link(o); obs.append(o)
        if o.parent is None: o.parent = root
        n += 1
    root.location = loc; root.rotation_euler.z = rz
    print('PLACED', tag, n, tuple(round(v, 2) for v in loc), flush=True)
    return root, obs


def to_world(root, lx, ly):
    return root.matrix_world @ Vector((lx, ly, 0))


# ---- ST11 竹屋前煉藥角：柳知微住村東，用巷4（H11）當她的屋子；門口北邊前院，背靠房子、正面朝巷子 ----
x11, y11 = 36.85, -50.06
r11, _ = place(ST + 'ST11_alchemy_corner/ST11_AlchemyCorner_v001.blend', 'STORY_ST11_AlchemyCorner', (x11, y11, gh(x11, y11) - .02), -1.246)
bpy.context.view_layer.update(); c11, s11 = math.cos(1.246), math.sin(1.246); gone = []
for o in list(bpy.data.objects):                                                           # 棚子範圍內原本的小擺設（盆栽等）清掉
    if o.type != 'MESH' or (o.name.startswith('H11_') and not o.name.startswith(('H11_FlowerPot', 'H11_PotLeaf'))) or o.name.startswith(('STORY_', 'ST11', 'Ground', 'Terrain')) or (o.parent is not None and o.parent.name.startswith('STORY_')): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; cx_ = sum(v.x for v in bb) / 8 - x11; cy_ = sum(v.y for v in bb) / 8 - y11
    lx, ly = cx_ * c11 - cy_ * s11, cx_ * s11 + cy_ * c11                                  # 轉回煉藥角自己的座標
    big = max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb))
    if -1.7 < lx < 2.5 and -1.35 < ly < 1.1 and big < 1.6: gone.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
print('ST11 removed', gone)
# ---- ST10 茶亭茶具：南邊官道旁茶亭（PAVILION 9,-140）北側那張長凳；茶盤沿凳子長邊，−Y 朝亭子中心 ----
bench = min((o for o in bpy.data.objects if o.name.startswith('PV01_Bench') and 'Leg' not in o.name), key=lambda o: (o.matrix_world.translation - Vector((9.7, -138.4, 0))).xy.length)
vw = [bench.matrix_world @ v.co for v in bench.data.vertices]; n_ = len(vw)
cx = sum(v.x for v in vw) / n_; cy = sum(v.y for v in vw) / n_; tz = max(v.z for v in vw)
sxx = sum((v.x - cx) ** 2 for v in vw); syy = sum((v.y - cy) ** 2 for v in vw); sxy = sum((v.x - cx) * (v.y - cy) for v in vw)
a10 = .5 * math.atan2(2 * sxy, sxx - syy)
if math.sin(a10) * (9 - cx) - math.cos(a10) * (-140 - cy) < 0: a10 += math.pi        # 讓 −Y 朝亭子中心
place(ST + 'ST10_tea_set/ST10_TeaSet_v002.blend', 'STORY_ST10_TeaSet', (cx + .05 * math.cos(a10), cy + .05 * math.sin(a10), tz), a10)
print('ST10 bench', bench.name, round(cx, 2), round(cy, 2), round(tz, 2), round(a10, 3))
# ---- ST01 土地祠：南邊官道進村前，路西側，正面朝路（東） ----
x, y = -11.0, -158.0
r1, obs1 = place(ST + 'ST01_earth_shrine/ST01_EarthShrine_v001.blend', 'STORY_ST01_EarthShrine', (x, y, gh(x, y) - .03), math.pi / 2)
# ---- ST09 祈願架＋故事那張祈願條：架子在土地祠右手邊（北）、往後退一點；那張「回來」換掉 ST01 神石底下沒字的紙條 ----
bpy.context.view_layer.update()
x9, y9 = x - .35, y + 1.75
r9, obs9 = place(ST + 'ST09_wish_slips/ST09_WishSlips_v001.blend', 'STORY_ST09_WishSlips', (x9, y9, gh(x9, y9) - .02), math.pi / 2)
bpy.context.view_layer.update()
old = next(o for o in obs1 if o.name.startswith('ST01_WishSlip')); key = next(o for o in obs9 if o.name.startswith('ST09_KeySlip'))
Mk = old.matrix_world.copy(); bpy.data.objects.remove(old, do_unlink=True)
key.parent = None; key.matrix_world = Mk @ Matrix.Translation((0, .055, 0))           # 紙條中心對齊原本那張

# ---- ST02 陣基石台：拱橋上游溪床中央；上游（北）是積水那側 ----
x, y = -49.33, 0.0
wz, wn = ray(x, y, ('Creek',)); bz = gh(x, y)
wz = wz if wz is not None else bz + 1.05      # 溪水面＝溪床 +1.05（a1_plan）
root_z = wz - .28                                                        # 台面高出水面約 0.27 m
r2, obs = place(ST + 'ST02_formation_base/ST02_FormationBase_v001.blend', 'STORY_ST02_FormationBase', (x, y, root_z), -math.pi / 2 - math.radians(9.5))
for o in obs:
    if o.name.startswith('ST02_Water'): bpy.data.objects.remove(o, do_unlink=True); continue
    if o.name.startswith('ST02_Platform') or o.name.startswith('ST02_CrackMudSide'):
        for v in o.data.vertices:
            if v.co.z < -.2: v.co.z = min(v.co.z, bz - root_z - .15)     # 側面往下接到溪床
    elif o.name.startswith('ST02_Pebble'): o.location.z += bz - root_z
    elif o.name.startswith('ST02_Lotus'): o.location.z += max(0, wz - root_z - .03) if o.type == 'MESH' and o.name.startswith('ST02_LotusLeaf') else 0
print('ST02 water', wz, wn, 'bed', bz, flush=True)

# ---- ST03 村口三燈柱：主路東側、H15 南邊；由南往北：油燈、油燈、青銅燈（最靠村子） ----
x, y = 7.0, -94.0
r3, _ = place(ST + 'ST03_bronze_lamp/ST03_VillageLamps_v001.blend', 'STORY_ST03_VillageLamps', (x, y, gh(x, y) - .02), math.pi / 2, ('ST03_GlowLight', 'ST03_OilLight', 'ST03_OilLight.001'))

# ---- ST04 村東竹屋：民居巷再往東的空地，正面朝西（村子那邊），四周補竹林 ----
x, y = 60.0, -32.0
r4, _ = place(ST + 'ST04_bamboo_house/ST04_BambooHouse_v001.blend', 'STORY_ST04_BambooHouse', (x, y, gh(x, y) - .05), -math.pi / 2)
bpy.context.view_layer.update()
clumps = [o for o in bpy.data.objects if o.name.startswith('Bamboo_Clump') and o.type == 'MESH']
groups = {}
for o in sorted(clumps, key=lambda o: o.name):                     # 每種竹叢只取一組（同一個編號尾碼的竹竿＋竹葉）；不能把全村的複本都拿來
    typ = o.name.split('_')[1]; suf = o.name.split('.')[-1] if '.' in o.name else ''
    if typ not in groups: groups[typ] = (suf, [])
    if groups[typ][0] == suf: groups[typ][1].append(o)
groups = {k: v[1] for k, v in groups.items()}
print('BAMBOO PICK', {k: [o.name for o in v] for k, v in groups.items()}, flush=True)
for k, (lx, ly) in enumerate(((-5.5, 5.0), (-1.0, 6.5), (3.5, 6.0), (7.0, 3.0), (7.5, -1.5), (-7.0, 1.0), (-7.5, -3.5), (6.5, -5.5))):
    g = list(groups.values())[k % len(groups)]; w = to_world(r4, lx, ly); ref = g[0].location.copy(); rz = R.uniform(0, 6.28)
    for o in g:
        c = o.copy(); sc.collection.objects.link(c); off = o.location - ref; c.location = Vector((w.x, w.y, gh(w.x, w.y))) + Matrix.Rotation(rz, 3, 'Z') @ off; c.rotation_euler.z = o.rotation_euler.z + rz
print('ST04 bamboo groups', len(groups), flush=True)
# 竹屋四周補草（村裡路邊草同一套原型 VG_Protos）：屋基留空，門前往西一條踩出來的土路
gc = bpy.data.collections.get('VG_Protos')
if gc:
    import numpy as np
    _gs = open(A1 + 'village_ground.py', encoding='utf-8').read(); exec(_gs[_gs.index('def scatter('):_gs.index('def pick(')], globals())
    T_ = []; inv = r4.matrix_world.inverted()
    while len(T_) < 24000:
        a = R.uniform(0, 6.283); rr = 16.0 * math.sqrt(R.random()); wx, wy = x + rr * math.cos(a), y + rr * math.sin(a)
        l = inv @ Vector((wx, wy, gh(wx, wy)))
        if -3.45 < l.x < 3.45 and -2.75 < l.y < 2.85: continue                    # 屋基＋台階
        edge = rr > 12.5 or (abs(l.x) < 4.3 and -3.4 < l.y < 3.6)                     # 外圈靠竹林、屋基邊：草高一點
        if abs(l.x + .1 + .25 * math.sin(l.y * .4)) < .55 and l.y < -2.7:            # 門前土路：只剩零星矮草
            if R.random() > .12: continue
            pid = R.randrange(6); s = R.uniform(.4, .65)
        else:
            q = R.random()
            if edge: pid = R.randrange(11, 14) if q < .25 else R.randrange(6, 11) if q < .6 else R.randrange(0, 6) if q < .8 else R.randrange(14, 17) if q < .9 else R.randrange(23, 25)
            else: pid = R.randrange(0, 6) if q < .5 else R.randrange(6, 11) if q < .72 else R.randrange(14, 17) if q < .82 else R.randrange(17, 19) if q < .94 else R.randrange(19, 23)
            s = R.uniform(.7, 1.15)
        T_.append((wx, wy, gh(wx, wy) - .012, R.uniform(0, 6.28), s, pid))
    scatter('ST04_Grass', T_, gc); print('ST04 grass', len(T_), flush=True)
else: print('ST04 grass: no VG_Protos', flush=True)

# ---- ST05 舊宅後院：H16 背面（西）；量 H16 的實際範圍 ----
H = [o for o in bpy.data.objects if o.name.startswith('H16_') and o.type == 'MESH']
xs, ys = [], []
for o in H:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        if abs(w.x - (-1.6)) < 12 and abs(w.y - 50.5) < 12: xs.append(w.x); ys.append(w.y)
xmin, ymid = min(xs), (min(ys) + max(ys)) / 2
print('H16 bounds', round(min(xs), 2), round(max(xs), 2), round(min(ys), 2), round(max(ys), 2), flush=True)
x, y = xmin - .05, ymid
r5, _ = place(ST + 'ST05_old_house_yard/ST05_OldHouseYard_v002.blend', 'STORY_ST05_OldHouseYard', (x, y, gh(x - 3.5, y) - .02), -math.pi / 2)
X0, X1, Y0, Y1 = xmin - 7.4, xmin - .1, ymid - 4.5, ymid + 4.5          # 院子範圍：裡面的樹拿掉（樹幹會插進田和木樁）
kill = []
for o in list(sc.objects):
    if o.name.startswith(('H16_', 'STORY_', 'ST05_')) or o.parent and o.parent.name.startswith('STORY_'): continue
    if o.type == 'MESH' and X0 < o.matrix_world.translation.x < X1 and Y0 < o.matrix_world.translation.y < Y1 and o.dimensions.z > 2.5:
        kill.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
print('ST05 removed', kill, flush=True)

# ---- ST06 碎瓦堆＋刻字瓦：ST05 後院左後牆角（後牆內面 y=-6.51、左牆內面 x=-4.22，ST05 自己的座標），旁邊是後門石板路的盡頭 ----
bpy.context.view_layer.update(); w6 = r5.matrix_world @ Vector((-4.22, -6.51, 0))
r6, _ = place(ST + 'ST06_tile_pile/ST06_TilePile_v001.blend', 'STORY_ST06_TilePile', (w6.x, w6.y, gh(w6.x, w6.y) - .02), r5.rotation_euler.z + math.pi / 2)
bpy.context.view_layer.update()

# ---- ST08 溪邊溫熱大白石：ST02 陣基石台上游約 4 m 的東岸（村子那側）水邊，長邊順著溪，水痕帶對齊溪水面；底部往下接到溪床 ----
x8, y8 = -45.7, 4.2
wz8, _ = ray(x8 - 1.5, y8, ('Creek',)); wz8 = wz8 if wz8 is not None else -.85
r8, obs8 = place(ST + 'ST08_warm_white_stone/ST08_WarmWhiteStone_v001.blend', 'STORY_ST08_WarmWhiteStone', (x8, y8, wz8 - .24), math.pi / 2)
bpy.context.view_layer.update()
for o in obs8:
    if o.name.startswith('ST08_WhiteStone'):
        for v in o.data.vertices:
            if v.co.z < .06: v.co.z = -1.0                                   # 水面下往下接到溪床（-1.9）
    elif o.name.startswith('ST08_Cobble'):
        p = o.matrix_world.translation; gz, gn = ray(p.x, p.y, None)
        if gz is not None and not (gn or '').startswith('Creek'): o.location.z += gz - p.z - .04
print('ST08 water', wz8, flush=True)

# ---- ST07 門檻＋舊信：H16 正門（朝東）。拿掉 H16 原本的門檻，換成 ST07 的老門檻＋門前石板（石板頂面＝最上一級台階 0.63 再高 1 cm）；攤開的信紙不擺 ----
ds = bpy.data.objects.get('H16_D0_dsill'); M = ds.matrix_world.copy(); th = M.to_euler().z - math.pi
ey7 = Vector((-math.sin(th), math.cos(th), 0)); ex7 = Vector((math.cos(th), math.sin(th), 0)); O7 = M.translation.copy(); O7.z = 0
bpy.data.objects.remove(ds, do_unlink=True)
# 12/12：整個門口換成 ST07 村子版（門框、門楣、兩扇拼板門＋門環、門檻、門枕石、門前石板＋兩級石階）；H16 原本的門和三級台階拿掉，牆用 H16 自己的
for o in [o for o in bpy.data.objects if o.name.startswith(('H16_D0_', 'H16_StepS'))]: bpy.data.objects.remove(o, do_unlink=True)
def cut_parts(name, test):
    """把物件裡 test(世界座標點列表) 為真的整塊（連在一起的一組面）刪掉"""
    o = bpy.data.objects.get(name)
    if not o: return 0
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world; seen = set(); kill = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; comp = []; seen.add(v)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        if test([M @ x.co for x in comp]): kill += comp
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); return len(kill)
# 有一叢竹子（Bamboo_Clump0_*.160）整叢跟 H16 重疊、從屋頂長出來 → 拿掉（旁邊 6–10 m 還有 V_Bamboo46/61/64 三叢）
for n in ('Bamboo_Clump0_Culms.160', 'Bamboo_Clump0_Leaves.160'):
    if bpy.data.objects.get(n): bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
sv = bpy.data.objects.get('V_Sieve.007')                                            # 靠在門邊的圓竹匾會插進新台階 → 往南挪開
if sv: M2 = sv.matrix_world.copy(); M2.translation.y -= .95; sv.matrix_world = M2
w7 = O7 + ey7 * .05
r7, obs7 = place(ST + 'ST07_threshold_letter/ST07_ThresholdLetter_v008v.blend', 'STORY_ST07_ThresholdLetter', (w7.x, w7.y, .64), th)
for o in obs7:
    if o.name.startswith('ST07_LetterOpen'): bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()

if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=A1 + 'village/A1_village_story.blend', compress=True)
if 'render' in AV:
    cam = bpy.data.objects.new('story_cam', bpy.data.cameras.new('story_cam')); sc.collection.objects.link(cam); sc.camera = cam
    sc.cycles.samples = 64; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    w5 = to_world(r5, 1.0, -3.5)
    SH = {'ST01': ((-1.5, -167, 2.6), (-11, -158, 1.2), 30), 'ST02': ((-44.5, -5.5, 0.9), (-49.3, 0, -0.6), 30), 'ST03': ((2.0, -110, 1.7), (6.5, -96, 2.0), 30),
          'ST04': ((46, -36, 2.2), (60, -32, 2.4), 26), 'ST06': (tuple(r6.matrix_world @ Vector((2.6, -3.0, 1.5))), tuple(r6.matrix_world @ Vector((.55, -.45, .25))), 30), 'ST05': ((w5.x - 9, w5.y - 7, 4.5), (w5.x, w5.y, .6), 30), 'ST05b': ((xmin - 9.5, ymid + 6, 2.0), (xmin, ymid, 1.6), 26),
          'ST07': (tuple(O7 + ey7 * 3.4 - ex7 * 1.1 + Vector((0, 0, 1.6))), tuple(O7 + ey7 * .1 + Vector((0, 0, 1.0))), 30), 'ST11': ((31.2, -52.8, 2.6), (36.85, -50.06, 1.9), 28), 'ST11b': ((35.43, -50.86, 2.35), (37.09, -49.98, 1.75), 30), 'ST10': ((8.74, -140.56, 1.55), (9.72, -138.4, .7), 30), 'ST10b': ((9.25, -139.2, 1.3), (9.55, -138.45, .86), 34), 'ST10w': ((5.3, -148.2, 2.4), (9.0, -139.5, 1.4), 28), 'ST09': ((-4.5, -154.5, 1.5), (-11.2, -157.0, .9), 32), 'ST09b': ((-10.15, -157.6, 1.42), (-10.86, -157.9, 1.03), 40), 'ST08': ((-53.4, 9.0, 1.1), (-46.0, 3.6, -.45), 28), 'ST08b': ((-46.3, 6.6, .9), (-45.8, 4.0, -.2), 32), 'ST07w': (tuple(O7 + ey7 * 6.5 - ex7 * 1.5 + Vector((0, 0, 2.6))), tuple(O7 + Vector((0, 0, 3.2))), 22), 'ST07b': (tuple(O7 + ey7 * 1.0 + ex7 * .3 + Vector((0, 0, 1.15))), tuple(O7 + ey7 * .1 + Vector((0, 0, .68))), 40)}
    only = next((a[5:].split(',') for a in AV if a.startswith('only=')), list(SH))
    for k in only:
        loc, tg, ln = SH[k]; cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ST + f'place_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('STORY DONE')
