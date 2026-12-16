# ---- 12/01 協作者模型放進村子（PR #119 #135 #136 #139、main 上的 WM、B 系列）----
#   由 a1_village.py exec 進來（共用它的變數：HOUSES、CREEK、gh、sc…）
TA = A1 + 'team-assets/'
_ACACHE = {}


def place_asset(rel, loc, rz=0.0, scale=1.0, tag='TEAM'):
    """匯入一次後重複用（共用 mesh）；只留 LOD0；FBX 的貼圖到它的 Textures 資料夾找"""
    path = TA + rel
    if not os.path.exists(path):
        print('MISSING', rel)
        return None
    if rel not in _ACACHE:
        before = set(bpy.data.objects)
        if path.endswith('.glb'):
            bpy.ops.import_scene.gltf(filepath=path)
        else:
            bpy.ops.import_scene.fbx(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        keep = []
        for o in new:
            if o.type != 'MESH' or any(k in o.name for k in ('LOD1', 'LOD2', 'LOD3', 'LOD4', 'Impostor', 'UCX', 'Collision')):
                continue
            keep.append(o)
        for o in keep:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for o in new:
            if o not in keep:
                bpy.data.objects.remove(o, do_unlink=True)
        tdir = os.path.join(os.path.dirname(path), 'Textures')
        for im in bpy.data.images:
            if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)) and os.path.isdir(tdir):
                c_ = os.path.join(tdir, os.path.basename(im.filepath.replace(chr(92), '/')))
                if os.path.exists(c_):
                    im.filepath = c_
        _ACACHE[rel] = [(o, o.matrix_world.copy()) for o in keep]
        objs = keep
    else:
        objs = []
        for o0, mw in _ACACHE[rel]:
            o = o0.copy(); sc.collection.objects.link(o); o.parent = None; o.matrix_world = mw; objs.append(o)   # 先脫離第一件的父物件，位置才不會跑掉
    root = bpy.data.objects.new(tag, None); sc.collection.objects.link(root)
    for o in objs:
        o.parent = root; o.matrix_parent_inverse = Matrix()
    root.location = loc; root.rotation_euler.z = rz; root.scale = (scale, scale, scale)
    return root


def HW(hid, lx, ly):
    x, y, w, d, st, f, tag = HOUSES[int(hid[1:]) - 1]
    rot = math.atan2(f[1] - y, f[0] - x) + math.pi / 2; c, s_ = math.cos(rot), math.sin(rot)
    wx, wy = x + lx * c - ly * s_, y + lx * s_ + ly * c
    return (wx, wy, gh(wx, wy) - .02), rot


TR_ = random.Random(1201)

# 水磨坊：溪上游 MILL 那段，水車立在東岸邊的水裡，磨坊在岸上
_my = MILL[1]; _cx = None
for _i in range(len(CREEK) - 1):
    _a, _b = CREEK[_i], CREEK[_i + 1]
    if min(_a[1], _b[1]) <= _my <= max(_a[1], _b[1]):
        _t = (_my - _a[1]) / (_b[1] - _a[1]); _cx = _a[0] + _t * (_b[0] - _a[0]); _fl = math.atan2(_b[1] - _a[1], _b[0] - _a[0])
if _cx is not None:
    _wz = gh(_cx, _my) + 1.05
    place_asset('creek-repair-b/WM01_MillHouse/WM01_MillHouse_v001.fbx', (_cx + 8.6, _my, gh(_cx + 8.6, _my) - .05), _fl + math.pi / 2, tag='MILLHOUSE')
    place_asset('creek-repair-b/WM02_WaterWheel/WM02_WaterWheel_v001.fbx', (_cx + 5.0, _my - .5, _wz + 1.6), _fl - math.pi / 2, tag='WATERWHEEL')
    place_asset('creek-repair-b/WM04_Millstones/WM04_Millstones_v001.fbx', (_cx + 11.5, _my - 5.5, gh(_cx + 11.5, _my - 5.5)), .4, tag='MILLSTONES')

# 煉丹房門前：燒著的銅爐、竹篩架、曬藥籃、石臼
_ad = Vector((-16 - ALCH[0], -66 - ALCH[1])).normalized(); _at = Vector((_ad.y, -_ad.x))
_af = Vector(ALCH) + _ad * 4.4
for (_rel, _off, _dy) in (('qingxi-alchemy-b/B01_BronzeFurnace/v001/B01_BronzeFurnace_heating.glb', -1.6, .0),
                          ('qingxi-alchemy-b/B04_BambooSortingTrays/v001/B04_BambooSortingTrays.glb', 1.2, -.3),
                          ('qingxi-alchemy-b/B04_BambooSortingTrays/v001/B04_BambooSortingTrays.glb', 2.0, .2),
                          ('qingxi-alchemy-b/B08_VentilatedDryingBasket/v001/B08_VentilatedDryingBasket.glb', -.2, .9),
                          ('qingxi-alchemy-b/B08_VentilatedDryingBasket/v001/B08_VentilatedDryingBasket.glb', .7, 1.1),
                          ('qingxi-alchemy-b/B03_StoneMortar/v001/B03_StoneMortar.glb', -2.6, .6)):
    _p = _af + _at * _off + _ad * _dy
    place_asset(_rel, (_p.x, _p.y, gh(_p.x, _p.y)), math.atan2(_ad.y, _ad.x) + math.pi / 2 + TR_.uniform(-.2, .2), tag='ALCHPROP')

# 民居巷、村口：瓜架、晾衣竿、菜畦、草垛、板車、扁擔籮筐、石磨、石槽（放在房子側邊，跟房子一起轉）
for (_hid, _rel, _sx, _sy, _r) in (
        ('H10', 'yard-roadside-c/VG02_v001.glb', 1, 0.0, 0), ('H11', 'yard-roadside-c/VG02_v001.glb', -1, .5, 0),
        ('H09', 'yard-roadside-c/VG03_v001.glb', -1, -1.0, math.pi / 2), ('H12', 'yard-roadside-c/VG03_v001.glb', 1, -.5, math.pi / 2),
        ('H08', 'yard-roadside-c/VG03_v001.glb', 1, .8, math.pi / 2),
        ('H12', 'yard-roadside-c/VG01_v001.glb', -1, .6, 0), ('H23', 'yard-roadside-c/VG01_v001.glb', -1, .8, 0), ('H24', 'yard-roadside-c/VG01_v001.glb', 1, .6, 0),
        ('H13', 'yard-roadside-c/VG04_01_v001.glb', 1, 1.0, 0), ('H19', 'yard-roadside-c/VG04_02_v001.glb', -1, .8, 0), ('H11', 'yard-roadside-c/VG04_02_v001.glb', 1, 1.5, 0),
        ('H15', 'yard-roadside-c/VG05_v001.glb', 1, -1.5, .3), ('H14', 'yard-roadside-c/VG06_v001.glb', 1, -2.2, 0),
        ('H14', 'yard-roadside-c/VG07_v001.glb', -1, -.8, 0), ('H09', 'yard-roadside-c/VG08_v001.glb', 1, -1.6, 0)):
    _h = HOUSES[int(_hid[1:]) - 1]
    _loc, _rot = HW(_hid, _sx * (_h[2] / 2 + 1.9), _sy * _h[3] / 2)
    place_asset(_rel, _loc, _rot + _r, tag='YARDPROP')

# 演武場：木人樁兩排
for _i in range(6):
    _x = YARD_C[0] - 5 + (_i % 3) * 3.2; _y = YARD_C[1] - 3 + (_i // 3) * 3.5
    place_asset('training-yard-a/TG01.fbx', (_x, _y, gh(_x, _y)), math.pi / 2 + TR_.uniform(-.15, .15), tag='DUMMY')
for o in list(bpy.data.objects):   # 方塊兵器架拿掉
    if o.name.startswith('WeaponRack'):
        bpy.data.objects.remove(o, do_unlink=True)

# 路邊：野花、乾草、碎石、疊石、稻草堆、柴捆，沿主路、民居巷、往溪小路兩側散放
_WS = ['wayside-c/WS01_01_v001.glb', 'wayside-c/WS01_02_v001.glb', 'wayside-c/WS02_01_v001.glb', 'wayside-c/WS02_02_v001.glb', 'wayside-c/WS03_v001.glb',
       'wayside-c/WS04_01_v001.glb', 'wayside-c/WS04_02_v001.glb', 'wayside-c/WS05_01_v001.glb', 'wayside-c/WS05_02_v001.glb', 'wayside-c/WS06_v001.glb']
_WW = [5, 5, 4, 4, 2, 2, 2, 1, 1, 1]


def _inside_house(px, py, pad=1.0):
    for (x, y, w, d, st, f, tag) in HOUSES:
        rot = math.atan2(f[1] - y, f[0] - x) + math.pi / 2
        dx, dy = px - x, py - y
        lx = dx * math.cos(-rot) - dy * math.sin(-rot); ly = dx * math.sin(-rot) + dy * math.cos(-rot)
        if abs(lx) < w / 2 + pad and abs(ly) < d / 2 + pad + 1.2:
            return True
    return False


_n = 0
for (_P, _hw) in ((ROAD_MAIN, 2.4), (LANE_HOME, 1.7), (PATH_WEST, 1.5)):
    for _i in range(len(_P) - 1):
        _a, _b = Vector(_P[_i]), Vector(_P[_i + 1]); _L = (_b - _a).length; _dv = (_b - _a).normalized(); _nv = Vector((-_dv.y, _dv.x))
        _t = TR_.uniform(0, 4)
        while _t < _L:
            _q = _a + _dv * _t + _nv * TR_.choice((-1, 1)) * (_hw + TR_.uniform(.4, 1.3))
            _t += TR_.uniform(3, 7)
            if _inside_house(_q.x, _q.y) or math.hypot(_q.x - PLAZA_C[0], _q.y - PLAZA_C[1]) < PLAZA_R + 1 or poly_d(_q.x, _q.y, CREEK) < 6.5 or _q.y < -135:
                continue
            place_asset(TR_.choices(_WS, _WW)[0], (_q.x, _q.y, gh(_q.x, _q.y) - .02), TR_.uniform(0, 6.28), TR_.uniform(.85, 1.15), tag='WAYSIDE')
            _n += 1
print('WAYSIDE', _n)
