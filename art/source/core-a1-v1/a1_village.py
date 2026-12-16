# A1 青溪村 真模型組裝（12/01）：以 a1_plan.py 的平面配置為準，方塊換成真模型，從設計圖同一個相機拍
#   blender -b --factory-startup -P a1_village.py -- [quick] [only=K1,E1] [save]
import bpy, sys, os, math, random, time
_T0 = time.time()
from mathutils import Vector, Matrix, Euler, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
ONLY = next((a[5:].split(',') for a in argv if a.startswith('only=')), ['K1'])
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
OUTV = A1 + 'village/'
os.makedirs(OUTV, exist_ok=True)

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 1. 地形、溪、路、樹、竹林等用平面配置腳本建（不放方塊房子、方塊', len(bpy.data.objects), flush=True)
# ---- 1. 地形、溪、路、樹、竹林等用平面配置腳本建（不放方塊房子、方塊橋）----
os.environ['A1_REAL'] = '1'
_old = sys.argv
sys.argv = ['blender', '--', 'quick', 'notop', 'only=__none__']
_MY = (argv, QUICK, ONLY)
exec(open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read())
sys.argv = _old
argv, QUICK, ONLY = _MY
sc = bpy.context.scene
for o in list(bpy.data.objects):   # 平面腳本的燈和相機拿掉，等一下重打
    if o.type in ('LIGHT', 'CAMERA'):
        bpy.data.objects.remove(o, do_unlink=True)

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 2. 共用材質與工具（掃描貼圖材質、石頭、草）----', len(bpy.data.objects), flush=True)
# ---- 2. 共用材質與工具（掃描貼圖材質、石頭、草）----
R = random.Random(2026)
print('STAGE', round(__import__('time').time() - _T0, 1), 'exec(open(A1 + qx_house_lib.py, encodi', len(bpy.data.objects), flush=True)
exec(open(A1 + 'qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=7)


def place_blend(path, loc, rot_z, tag):
    """把一個模型 .blend 裡的物件（不含預覽地板、燈、相機）搬進來，掛在一個空物件下面"""
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if not n.startswith(('Plane', 'Cube', 'Camera', 'Light', 'Sun', 'Point'))]
    root = bpy.data.objects.new(tag, None); sc.collection.objects.link(root)
    n = 0
    for o in dst.objects:
        if o is None or o.type not in ('MESH', 'CURVE', 'EMPTY'):   # 空物件也要搬：窗、門、攤子都掛在它底下
            continue
        sc.collection.objects.link(o)
        if o.parent is None:
            o.parent = root
        n += 1
    root.location = loc; root.rotation_euler.z = rot_z
    print('PLACED', tag, n)
    return root


def place_glb(path, loc, rot_z, tag):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(tag, None); sc.collection.objects.link(root)
    for o in new:
        if any(k in o.name for k in ('LOD1', 'LOD2', 'LOD3', 'UCX', 'Collision')):
            bpy.data.objects.remove(o, do_unlink=True); continue
        if o.parent is None:
            o.parent = root
    root.location = loc; root.rotation_euler.z = rot_z
    return root


def face_rot(x, y, f):
    return math.atan2(f[1] - y, f[0] - x) + math.pi / 2


print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 3. 房子：自己做的五棟放到指定位置，其餘用協作者的房子輪流（每棟', len(bpy.data.objects), flush=True)
# ---- 3. 房子：自己做的五棟放到指定位置，其餘用協作者的房子輪流（每棟不同就好）----
MINE = {
        }
TEAM = ['VL01_LongEmptyHouse_v001', 'VL02_MovedInHouse_v001', 'VL03_HalfCollapsedHouse_v001', 'VL04_DiligentFamilyHouse_v001',
        'VL05_ElderlyCoupleHouse_v001', 'VH02_LCourtyardHouse_v001', 'VH03_NarrowCottage_v001']
ti = 0
GEN = A1 + 'gen/'
HPROPS = []
FACE_OVERRIDE = {}   # 12/01：正面（窗＋門廊）朝溪下游，跟設計圖 K1 一樣
for (x, y, w, d, st, face0, tag) in HOUSES:
    face = FACE_OVERRIDE.get(tag, face0)
    z = gh(x, y) - .05
    slot = f'H{HOUSES.index((x, y, w, d, st, face0, tag)) + 1:02d}'
    if tag in MINE and os.path.exists(A1 + MINE[tag]):
        place_blend(A1 + MINE[tag], (x, y, z), face_rot(x, y, face), 'HOUSE_' + tag)
    elif os.path.exists(A1 + 'gen2/' + slot + '.blend'):   # 12/04 升級版（窗、門、灰牆、石腳、石階、掛串）
        _hr = place_blend(A1 + 'gen2/' + slot + '.blend', (x, y, z), face_rot(x, y, face), 'HOUSE_' + tag)
        HPROPS.append((_hr, A1 + 'gen2/' + slot + '_props.json'))
    elif os.path.exists(GEN + slot + '.blend'):   # 12/01：每個位置照設計圖裡那棟的樣子生成（qx_house_gen.py）
        place_blend(GEN + slot + '.blend', (x, y, z), face_rot(x, y, face), 'HOUSE_' + tag)
    elif tag == '村口右 雜貨鋪' and os.path.exists('D:/chengtian/1-進行中/codex-a1-houses/out/H15_EntranceShop_v003.glb'):
        place_glb('D:/chengtian/1-進行中/codex-a1-houses/out/H15_EntranceShop_v003.glb', (x, y, z), face_rot(x, y, face), 'HOUSE_' + tag)
    else:
        f = A1 + 'assets/' + TEAM[ti % len(TEAM)] + '.glb'; ti += 1
        if os.path.exists(f):
            place_glb(f, (x, y, z), face_rot(x, y, face), 'HOUSE_' + tag)
if os.path.exists(A1 + 'h_alch/HA_AlchemyHut_v001.blend'):
    place_blend(A1 + 'h_alch/HA_AlchemyHut_v001.blend', (ALCH[0], ALCH[1], gh(*ALCH) - .05), face_rot(ALCH[0], ALCH[1], (-16, -66)), 'HOUSE_煉丹房')

# 12/01：廣場整套（老樟樹場景做好的樹台石牆、石階、石椅、不規則石板、17 款布篷攤＋貨物、草藥架、花草）搬進來，換掉方塊
PZB = A1 + 'plaza/PZ_Plaza_v003.blend'
if os.path.exists(PZB):
    for o in list(bpy.data.objects):
        if o.name.startswith(('Platform', 'Steps', 'StepS', 'StepN', 'Bench', 'StallTable', 'StallRoof', 'StallPole', 'StallGoods')):
            bpy.data.objects.remove(o, do_unlink=True)
    place_blend(PZB, (0, 0, gh(0, 0)), 0, 'PLAZA')
    _pe = bpy.data.objects.new('PLAZA_PROPS', None); sc.collection.objects.link(_pe); _pe.location = (0, 0, gh(0, 0)); HPROPS.append((_pe, A1 + 'plaza/PZ_props.json'))
# 12/01：村口石燈籠 LT01 換掉方塊燈
LTB = A1 + 'lt01/LT01_StoneLantern_v002.blend'
if os.path.exists(LTB):
    for o in list(bpy.data.objects):
        if o.name.startswith(('Lamp', 'LampCap', 'LampHead', 'LampGlow')):
            bpy.data.objects.remove(o, do_unlink=True)
    for (lx, ly) in LAMPS:
        place_blend(LTB, (lx, ly, gh(lx, ly) - .03), R.uniform(-.06, .06), 'LANTERN')
        with bpy.data.libraries.load(LTB, link=False) as (_s, _d):
            _d.objects = [n for n in _s.objects if n == 'LT01_Light']
        for _o in _d.objects:
            if _o:
                sc.collection.objects.link(_o); _o.location = (lx, ly, gh(lx, ly) + 2.30)
# 12/01：別的資料夾存的房子（Codex 的）貼圖路徑是相對路徑，找不到就到共用貼圖資料夾按檔名重接
import os as _os3
for _im in bpy.data.images:
    _fp = bpy.path.abspath(_im.filepath) if _im.filepath else ''
    if _im.filepath and not _os3.path.exists(_fp):
        _cand = TEXD + _os3.path.basename(_im.filepath.replace(chr(92), '/'))
        if _os3.path.exists(_cand):
            _im.filepath = _cand; _im.reload(); print('RELINK', _im.name)

# 12/01：村子場景物件數上萬，bpy.ops 每次都要更新整個場景（一根竹籬要半秒）→ 村子裡的 box／cyl 改用 bmesh 直接建
def box(name, c, s, m, rot=(0, 0, 0), bev=0.0):
    bm_ = bmesh.new()
    M_ = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1))
    bmesh.ops.create_cube(bm_, size=1, matrix=M_)
    o = from_bm(bm_, name, m)
    if bev:
        b_ = o.modifiers.new('bv', 'BEVEL'); b_.width = bev; b_.segments = 2
    return o


def cyl(name, a, b, r, m, v=8, r2=None):
    a, b = Vector(a), Vector(b); d = b - a
    bm_ = bmesh.new()
    M_ = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm_, cap_ends=True, segments=v, radius1=r, radius2=(r if r2 is None else r2), depth=max(d.length, 1e-4), matrix=M_)
    return from_bm(bm_, name, m)

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 4. 石拱橋：橋身沿 PATH_WEST 方向，原點在水面 ---', len(bpy.data.objects), flush=True)
# ---- 4. 石拱橋：橋身沿 PATH_WEST 方向，原點在水面 ----
ang = math.atan2(PATH_WEST[3][1] - PATH_WEST[1][1], PATH_WEST[3][0] - PATH_WEST[1][0])
WZ = gh(*BRIDGE) + 1.05
if os.path.exists(A1 + 'br01/BR01_StoneArchBridge_v001.blend'):
    place_blend(A1 + 'br01/BR01_StoneArchBridge_v001.blend', (BRIDGE[0], BRIDGE[1], WZ - .05), ang, 'BRIDGE')
for (px, py) in (PAVILION, PAV2):
    if os.path.exists(A1 + 'pv01/PV01_HexPavilion_v001.blend'):
        place_blend(A1 + 'pv01/PV01_HexPavilion_v001.blend', (px, py, gh(px, py) - .1), R.uniform(0, 1), 'PAVILION')
for o in list(bpy.data.objects):   # 平面腳本的方塊涼亭拿掉
    if o.name.startswith(('PavPost', 'PavRoof', 'PavBase')):
        bpy.data.objects.remove(o, do_unlink=True)

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 5. 溪岸（12/01 第二版）：圓鈍大石一層層疊（不是方磚）、石', len(bpy.data.objects), flush=True)
# ---- 5. 溪岸（12/01 第二版）：圓鈍大石一層層疊（不是方磚）、石縫長草、岸頂長芒草野花；溪中露出水面的溪石；岸邊掛燈木柱 ----
import bmesh
RB = random.Random(505)
pts = []
for i in range(len(CREEK) - 1):
    a_, b_ = Vector(CREEK[i]), Vector(CREEK[i + 1])
    n = int((b_ - a_).length / .5)
    for k in range(n):
        pts.append((a_.lerp(b_, k / n), (b_ - a_).normalized()))


def boulder(bm, c, sx, sy, sz, rotz, tvl, tv):
    m = Matrix.Translation(c) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Diagonal((sx, sy, sz, 1))
    r = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=m)
    sd = Vector((c.x * .7, c.y * .7, c.z))
    for v in r['verts']:
        d = (v.co - c)
        v.co += d * (.22 * noise.noise(sd + v.co * 1.8) + .08 * noise.noise(sd * 3 + v.co * 5))
        if v.co.z < c.z - sz * .5:   # 底平一點（坐得住）
            v.co.z = c.z - sz * .5 + (v.co.z - (c.z - sz * .5)) * .3
    tvl.extend([tv] * len(r['verts']))


TEXD = 'D:/chengtian/4-素材與快取/polyhaven-ground/'


def mat_boulder():
    # 溪石：苔石掃描（不是砌牆石，才不會一格一格像龜殼）＋朝上的面長苔
    m = bpy.data.materials.new('V_Boulder'); N, L, B = nodes(m)
    c, r, n = scan_set(N, L, 'mossy_rock', 1.3)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    tint = ramp(N, [(0, (.7, .68, .62)), (1, (1.05, 1.0, .92))]); L.new(at.outputs['Fac'], tint.inputs[0])
    mm = N.new('ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1; L.new(c.outputs['Color'], mm.inputs[1]); L.new(tint.outputs['Color'], mm.inputs[2])
    L.new(mm.outputs[0], B.inputs['Base Color']); L.new(r.outputs['Color'], B.inputs['Roughness']); L.new(n.outputs['Normal'], B.inputs['Normal'])
    return m


M_ROCK = mat_boulder() if os.path.exists(TEXD + 'mossy_rock_diff_2k.png') else M_ST
bm = bmesh.new(); tvs = []
tuft_pts = []
# 12/01 晚：溪岸改成乾砌石牆（使用者：圓石一排像沙包）——方石一層層錯縫砌、往上略收、頂上一排壓頂石，石縫長草
_PP = [(p, dvec) for p, dvec in pts if -75 < p.y < 15]
for side in (-1, 1):
    # 連續段（避開橋頭和洗衣石階附近留缺口，看起來自然）
    for course in range(6):
        t = RB.uniform(0, .4) if course % 2 else 0.0
        while t < len(_PP) * .5 - .5:
            ln = RB.uniform(.45, .85)
            i0 = int((t + ln / 2) / .5)
            if i0 >= len(_PP):
                break
            p, dvec = _PP[i0]
            nrm = Vector((-dvec.y, dvec.x))
            q = p + nrm * side * (4.7 + course * .07)
            qt = p + nrm * side * 6.4
            zt = gh(qt.x, qt.y) + .02; zb = gh(p.x, p.y) + .25
            hh = (zt - zb) / 6
            z = zb + course * hh
            if hh < .08:
                t += ln; continue
            hh_ = hh * RB.uniform(.85, 1.05)
            M_ = Matrix.Translation((q.x, q.y, z + hh_ / 2)) @ Matrix.Rotation(math.atan2(dvec.y, dvec.x) + RB.uniform(-.06, .06), 4, 'Z') @ Matrix.Rotation(RB.uniform(-.05, .05), 4, 'X') @ Matrix.Diagonal((ln * .95, RB.uniform(.38, .5), hh_ * .94, 1))
            r_ = bmesh.ops.create_cube(bm, size=1, matrix=M_)
            for v_ in r_['verts']:
                v_.co += Vector((RB.uniform(-.025, .025), RB.uniform(-.025, .025), RB.uniform(-.02, .02)))
            tvs.extend([RB.random()] * 8)
            if course in (1, 3) and RB.random() < .25:
                tuft_pts.append(Vector((q.x, q.y, z + hh_)) + (nrm * side * .25).to_3d())
            t += ln
    # 壓頂石：大塊扁石
    t = 0.0
    while t < len(_PP) * .5 - .5:
        ln = RB.uniform(.6, 1.0); i0 = int((t + ln / 2) / .5)
        if i0 >= len(_PP):
            break
        p, dvec = _PP[i0]; nrm = Vector((-dvec.y, dvec.x))
        q = p + nrm * side * 5.25; qt = p + nrm * side * 6.4; zt = gh(qt.x, qt.y) + .02
        M_ = Matrix.Translation((q.x, q.y, zt + .07)) @ Matrix.Rotation(math.atan2(dvec.y, dvec.x) + RB.uniform(-.05, .05), 4, 'Z') @ Matrix.Diagonal((ln * .96, .75, .16, 1))
        r_ = bmesh.ops.create_cube(bm, size=1, matrix=M_)
        for v_ in r_['verts']:
            v_.co += Vector((RB.uniform(-.03, .03), RB.uniform(-.03, .03), RB.uniform(-.02, .02)))
        tvs.extend([RB.random() * .6 + .2] * 8)
        t += ln
bk = from_bm(bm, 'CreekBank', M_ST)
_bkb = bk.modifiers.new('bv', 'BEVEL'); _bkb.width = .035; _bkb.segments = 2; _bkb.limit_method = 'NONE'
at = bk.data.attributes.new('tv', 'FLOAT', 'POINT')
for i in range(len(bk.data.vertices)):
    at.data[i].value = tvs[i]
for pl in bk.data.polygons:
    pl.use_smooth = False
# 溪中石頭：一部分露出水面
ROCKS_C = []
bm = bmesh.new(); tvs = []
for p, dvec in pts[::2]:
    if not (-80 < p.y < 20):
        continue
    nrm = Vector((-dvec.y, dvec.x))
    for _ in range(RB.choice((0, 1, 1, 2))):
        c2 = p + nrm * RB.uniform(-3.8, 3.8)
        s_ = RB.uniform(.15, .45)
        c = Vector((c2.x, c2.y, gh(p.x, p.y) + .9 + RB.uniform(-.2, .15)))
        boulder(bm, c, s_ * 1.3, s_, s_ * .6, RB.uniform(0, 6.28), tvs, RB.random())
        ROCKS_C.append((c, s_, dvec, gh(p.x, p.y) + 1.05))
rk = from_bm(bm, 'CreekRocks', M_ROCK)
at = rk.data.attributes.new('tv', 'FLOAT', 'POINT')
for i in range(len(rk.data.vertices)):
    at.data[i].value = tvs[i]
for pl in rk.data.polygons:
    pl.use_smooth = True

# 石縫草、岸頂芒草（米白花穗）、小野花
M_BG = bpy.data.materials.new('V_BankGrass'); _n1, _l1, _b1 = nodes(M_BG)
_t1 = _n1.new('ShaderNodeTexCoord'); _z1 = noise_tex(_n1, .8, 3, .5, _t1.outputs['Object'], _l1)
_r1 = ramp(_n1, [(.3, (.07, .12, .03)), (.6, (.16, .22, .06)), (.85, (.32, .32, .1))]); _l1.new(_z1.outputs['Fac'], _r1.inputs[0]); _l1.new(_r1.outputs['Color'], _b1.inputs['Base Color'])
_b1.inputs['Roughness'].default_value = .6; _b1.inputs['Transmission Weight'].default_value = .12
M_PLUME = mat_simple('V_Plume', [(.3, (.62, .55, .42)), (.7, (.82, .76, .62))], 20, .8, .2)
M_WF = [mat_simple('V_WFw', [(.3, (.85, .83, .76)), (.7, (.95, .93, .88))], 5, .6, 0), mat_simple('V_WFp', [(.3, (.45, .3, .6)), (.7, (.6, .42, .72))], 5, .6, 0)]
bmg, bmp, bmw0, bmw1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()


def blades(bm_, base, n, hmin, hmax, wmin=.01, wmax=.02, spread=.12):
    for _ in range(n):
        a = RB.uniform(0, 6.28); lean = RB.uniform(.15, .6); hh = RB.uniform(hmin, hmax); w = RB.uniform(wmin, wmax)
        dv = Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized(); sd = Vector((-math.sin(a), math.cos(a), 0)) * w
        b0 = base + Vector((RB.uniform(-spread, spread), RB.uniform(-spread, spread), 0))
        mid = b0 + dv * hh * .55; tip = b0 + dv * hh + Vector((math.cos(a), math.sin(a), -.35)) * hh * .35
        vs = [bm_.verts.new(b0 - sd), bm_.verts.new(b0 + sd), bm_.verts.new(mid + sd * .7), bm_.verts.new(mid - sd * .7)]
        bm_.faces.new(vs); t = bm_.verts.new(tip); bm_.faces.new((vs[3], vs[2], t))


for c in tuft_pts:
    blades(bmg, c, RB.randint(6, 12), .2, .45)
for p, dvec in pts[::2]:
    if not (-75 < p.y < 15):
        continue
    nrm = Vector((-dvec.y, dvec.x))
    for side in (-1, 1):
        q = p + nrm * side * RB.uniform(5.6, 7.5)
        if False and RB.random() < .22:   # 芒草交給協作者（QP02）；原本的像白鐵絲，拿掉。芒草叢：細長葉＋幾支彎垂的花穗
            base = Vector((q.x, q.y, gh(q.x, q.y)))
            blades(bmg, base, RB.randint(14, 24), .5, 1.1, .008, .014, .2)
            for _ in range(RB.randint(3, 7)):
                a = RB.uniform(0, 6.28); hh = RB.uniform(1.0, 1.6)
                s0 = base + Vector((RB.uniform(-.15, .15), RB.uniform(-.15, .15), 0))
                top = s0 + Vector((math.cos(a) * .25, math.sin(a) * .25, hh))
                bmesh.ops.create_cone(bmp, segments=4, radius1=.006, radius2=.004, depth=(top - s0).length, matrix=Matrix.Translation((s0 + top) / 2) @ (top - s0).to_track_quat('Z', 'Y').to_matrix().to_4x4())
                for k in range(22):   # 花穗：一串往外垂的細絲（細、毛茸茸，不是一顆顆）
                    t = k / 21
                    pp = top + Vector((math.cos(a) * .22 * t + RB.uniform(-.025, .025), math.sin(a) * .22 * t + RB.uniform(-.025, .025), -.25 * t * t + RB.uniform(-.02, .02)))
                    dd = Vector((math.cos(a) * .5 + RB.uniform(-.4, .4), math.sin(a) * .5 + RB.uniform(-.4, .4), -.6)).normalized()
                    bmesh.ops.create_cone(bmp, segments=3, radius1=.005, radius2=.001, depth=.09, matrix=Matrix.Translation(pp + dd * .045) @ dd.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        elif RB.random() < .3:   # 小野花
            base = Vector((q.x, q.y, gh(q.x, q.y)))
            blades(bmg, base, RB.randint(4, 8), .15, .3)
            tgt = bmw0 if RB.random() < .6 else bmw1
            for _ in range(RB.randint(4, 9)):
                pp = base + Vector((RB.uniform(-.25, .25), RB.uniform(-.25, .25), RB.uniform(.18, .38)))
                bmesh.ops.create_icosphere(tgt, subdivisions=1, radius=.025, matrix=Matrix.Translation(pp) @ Matrix.Diagonal((1, 1, .5, 1)))
from_bm(bmg, 'V_BankGrass', M_BG); from_bm(bmp, 'V_Plume', M_PLUME); from_bm(bmw0, 'V_FlowerW', M_WF[0]); from_bm(bmw1, 'V_FlowerP', M_WF[1])

# 岸邊掛燈木柱（東岸路邊、橋頭另一側）
M_LGLOW = bpy.data.materials.new('V_LampGlow'); _n2, _l2, _b2 = nodes(M_LGLOW)
_b2.inputs['Base Color'].default_value = (1, .55, .2, 1); _b2.inputs['Emission Color'].default_value = (1, .55, .2, 1); _b2.inputs['Emission Strength'].default_value = 6
_bd = Vector((math.cos(math.atan2(PATH_WEST[3][1] - PATH_WEST[1][1], PATH_WEST[3][0] - PATH_WEST[1][0])), math.sin(math.atan2(PATH_WEST[3][1] - PATH_WEST[1][1], PATH_WEST[3][0] - PATH_WEST[1][0]))))
_bs = Vector((-_bd.y, _bd.x))
LAMPS_V = [Vector(BRIDGE) + _bd * 9.2 + _bs * 1.9, Vector(BRIDGE) - _bd * 9.2 + _bs * 1.9, Vector((-38.5, -39.5))]   # 兩個橋頭＋18 號門前
for (xx, yb) in [(v.x, v.y) for v in LAMPS_V]:
    z0 = gh(xx, yb)
    cyl('V_LampPost', (xx, yb, z0), (xx, yb, z0 + 3.2), .07, M_WD, 8)
    box('V_LampArm', (xx - .35, yb, z0 + 3.05), (.8, .08, .08), M_WD, bev=.01)
    cyl('V_LampBrace', (xx, yb, z0 + 2.65), (xx - .45, yb, z0 + 3.02), .03, M_WD, 6)
    cyl('V_LampStr', (xx - .65, yb, z0 + 3.0), (xx - .65, yb, z0 + 2.78), .006, M_STRAW, 4)
    box('V_LampBody', (xx - .65, yb, z0 + 2.58), (.26, .26, .34), M_LGLOW, bev=.01)
    for dx in (-.13, .13):
        for dy in (-.13, .13):
            box('V_LampFrame', (xx - .65 + dx, yb + dy, z0 + 2.58), (.025, .025, .36), M_WD2)
    box('V_LampTop', (xx - .65, yb, z0 + 2.78), (.34, .34, .05), M_WD2, bev=.01)
    bpy.ops.object.light_add(type='POINT', location=(xx - .65, yb, z0 + 2.55)); _pl = bpy.context.object; _pl.data.energy = 40; _pl.data.color = (1, .55, .22)
# 東岸小路邊的木柵欄（橋頭到 18 號之間）
_fp = [p for p, d in pts if -33 < p.y < -20]
_prev = None
for k, (p, dvec) in enumerate([(p, d) for p, d in pts if -33 < p.y < -20][::2]):
    q = p + Vector((-dvec.y, dvec.x)) * 7.6
    z0 = gh(q.x, q.y)
    cyl('V_FencePost', (q.x, q.y, z0), (q.x + R.uniform(-.02, .02), q.y, z0 + 1.0 + R.uniform(-.05, .05)), .045, M_WD, 6)
    if _prev is not None:
        for hz in (.4, .8):
            cyl('V_FenceRail', (_prev.x, _prev.y, gh(_prev.x, _prev.y) + hz), (q.x, q.y, z0 + hz + R.uniform(-.03, .03)), .028, M_WD, 6)
    _prev = q
# 東岸花圃（橋頭到 18 號之間，紫花＋白花＋大葉）、18 號門前陶甕竹簍
bmF0, bmF1, bmFL = bmesh.new(), bmesh.new(), bmesh.new()
for p, dvec in [(p, d) for p, d in pts if -34 < p.y < -18]:
    for _ in range(4):
        q = p + Vector((-dvec.y, dvec.x)) * R.uniform(5.8, 7.2) + dvec * R.uniform(-.3, .3)
        z0 = gh(q.x, q.y)
        blades(bmg2 if False else bmFL, Vector((q.x, q.y, z0)), R.randint(5, 9), .25, .55, .012, .025, .15)
        tgt = bmF1 if R.random() < .65 else bmF0
        for _k in range(R.randint(5, 10)):
            pp = Vector((q.x + R.uniform(-.2, .2), q.y + R.uniform(-.2, .2), z0 + R.uniform(.3, .6)))
            bmesh.ops.create_icosphere(tgt, subdivisions=1, radius=.028, matrix=Matrix.Translation(pp) @ Matrix.Diagonal((1, 1, 1.8, 1)))
from_bm(bmF0, 'V_BedW', M_WF[0]); from_bm(bmF1, 'V_BedP', M_WF[1]); from_bm(bmFL, 'V_BedLeaf', M_BG)

# 垂柳（WL01）：平面圖的柳樹位置＋K1 鏡頭左前方一棵
WLB = A1 + 'wl01/WL01_Willow_s1.blend'
TR06 = ['D:/chengtian/4-素材與快取/team-trees/TR06_A.fbx', 'D:/chengtian/4-素材與快取/team-trees/TR06_B.fbx', 'D:/chengtian/4-素材與快取/team-trees/TR06_C.fbx']


def place_tr06(path, loc, rz, tag):   # 協作者 John 的垂柳 TR06 v002（只留 LOD0）
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(tag, None); sc.collection.objects.link(root)
    for o in new:
        if not o.name.endswith('LOD0'):
            bpy.data.objects.remove(o, do_unlink=True); continue
        o.parent = root
    for im in bpy.data.images:
        if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):
            cand = 'D:/chengtian/4-素材與快取/team-trees/' + os.path.basename(im.filepath)
            if os.path.exists(cand):
                im.filepath = cand
    root.location = loc; root.rotation_euler.z = rz
    # 12/01：FBX 裡的葉材質 M_TreeV2_Leaf 沒有貼圖（渲成白色）→ 補柳綠、透光、深淺雜訊；樹皮 V2 沒有底色 → 補灰褐
    for lm in [m for m in bpy.data.materials if m.name.startswith('M_TreeV2_Leaf') and not m.get('fixed')]:
        lm['fixed'] = 1; lm.use_nodes = True; _N, _L = lm.node_tree.nodes, lm.node_tree.links
        _B = next(n for n in _N if n.type == 'BSDF_PRINCIPLED')
        _tc = _N.new('ShaderNodeTexCoord'); _nz = _N.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = .8; _L.new(_tc.outputs['Object'], _nz.inputs['Vector'])
        _rp = _N.new('ShaderNodeValToRGB'); _rp.color_ramp.elements[0].color = (.09, .16, .03, 1); _rp.color_ramp.elements[1].color = (.30, .38, .09, 1); _L.new(_nz.outputs['Fac'], _rp.inputs[0])
        _L.new(_rp.outputs['Color'], _B.inputs['Base Color']); _B.inputs['Roughness'].default_value = .55; _B.inputs['Transmission Weight'].default_value = .25
    for bm_ in [m for m in bpy.data.materials if m.name.startswith('M_TreeV2_Bark') and not m.get('fixed')]:
        bm_['fixed'] = 1; _B = next(n for n in bm_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _B.inputs['Base Color'].default_value = (.12, .09, .065, 1)


if all(os.path.exists(f) for f in TR06):
    _WL = [w if w != (-39, -42) else (-35, -50) for w in WILLOWS] + [(-54.2, -35.4)]
    for k, (wx, wy) in enumerate(_WL):
        place_tr06(TR06[k % 3], (wx, wy, gh(wx, wy) - .1), R.uniform(0, 6.28), f'WILLOW{k}')
elif os.path.exists(WLB):
    _WL = [w if w != (-39, -42) else (-35, -50) for w in WILLOWS] + [(-54.2, -35.4)]   # 18 號門前那棵移開（擋房子）；K1 鏡頭左邊一棵，只讓柳條垂進畫面左上
    for k, (wx, wy) in enumerate(_WL):
        place_blend(WLB, (wx, wy, gh(wx, wy) - .15), R.uniform(0, 6.28), f'WILLOW{k}')

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 6. 地面材質：頂點色當底色（草地／路／石板），乘上掃描泥土的細節', len(bpy.data.objects), flush=True)
# ---- 6. 地面材質：頂點色當底色（草地／路／石板），乘上掃描泥土的細節，草地區撒草叢 ----
g = bpy.data.objects['Ground']
# 12/01：廣場石板（老樟樹場景搬來的）東半邊比村子地面低 .1–.4 m，被地面蓋住 → 廣場範圍地面往下壓 .45 m，外圈漸變回來
for _v in g.data.vertices:
    _r = math.hypot(_v.co.x - PLAZA_C[0], _v.co.y - PLAZA_C[1])
    if _r < 24:
        _v.co.z -= .45 * (1 - sstep(22.5, 24, _r))
g.data.update()
gm = g.data.materials[0]; N_, L_ = gm.node_tree.nodes, gm.node_tree.links
Bg = next(n for n in N_ if n.type == 'BSDF_PRINCIPLED')
vc = next(n for n in N_ if n.type == 'VERTEX_COLOR')
mud = 'D:/chengtian/4-素材與快取/polyhaven-ground/brown_mud_02_diff_2k.png'
if os.path.exists(mud):
    t = N_.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(mud)
    tc = N_.new('ShaderNodeTexCoord'); mp = N_.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.4, .4, .4)
    L_.new(tc.outputs['Object'], mp.inputs['Vector']); L_.new(mp.outputs[0], t.inputs['Vector'])
    mm = N_.new('ShaderNodeMixRGB'); mm.blend_type = 'OVERLAY'; mm.inputs[0].default_value = .8
    L_.new(vc.outputs['Color'], mm.inputs[1]); L_.new(t.outputs['Color'], mm.inputs[2]); L_.new(mm.outputs[0], Bg.inputs['Base Color'])
    nmp = 'D:/chengtian/4-素材與快取/polyhaven-ground/brown_mud_02_nor_gl_2k.png'
    tn = N_.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(nmp); tn.image.colorspace_settings.name = 'Non-Color'
    L_.new(mp.outputs[0], tn.inputs['Vector']); nm = N_.new('ShaderNodeNormalMap'); L_.new(tn.outputs['Color'], nm.inputs['Color']); L_.new(nm.outputs['Normal'], Bg.inputs['Normal'])
# 水：深綠透明、反光
wm = bpy.data.materials['Water']; Bw = next(n for n in wm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
Bw.inputs['Base Color'].default_value = (.05, .12, .10, 1); Bw.inputs['Roughness'].default_value = .04; Bw.inputs['Transmission Weight'].default_value = .5

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 12/01 溪水白浪：露出水面的石頭上游一圈白沫、下游拖一條碎浪；', len(bpy.data.objects), flush=True)
# ---- 12/01 溪水白浪：露出水面的石頭上游一圈白沫、下游拖一條碎浪；石堰下方一排白浪；水面加順流波紋 ----
M_FOAM = bpy.data.materials.new('V_Foam'); _fn, _fl, _fb = nodes(M_FOAM)
_fb.inputs['Base Color'].default_value = (.85, .88, .88, 1); _fb.inputs['Roughness'].default_value = .5
_ftc = _fn.new('ShaderNodeTexCoord'); _fnz = noise_tex(_fn, 9, 6, .6, _ftc.outputs['Object'], _fl)
_frp = ramp(_fn, [(.5, (0, 0, 0)), (.7, (.85, .85, .85))]); _fl.new(_fnz.outputs['Fac'], _frp.inputs[0])
_fl.new(_frp.outputs['Color'], _fb.inputs['Alpha'])
try:
    M_FOAM.blend_method = 'HASHED'
except Exception:
    pass
bmf = bmesh.new(); FR = random.Random(909)
for (c, s_, dvec, wz) in ROCKS_C:
    if c.z + s_ * .6 * .55 < wz + .08 or FR.random() < .45:      # 只有明顯露出水面的石頭起浪
        continue
    fl = Vector((dvec.x, dvec.y, 0))
    for k in range(6):                      # 上游半圈
        a = math.atan2(-fl.y, -fl.x) + FR.uniform(-1.3, 1.3)
        q = Vector((c.x, c.y, wz + .012)) + Vector((math.cos(a), math.sin(a), 0)) * s_ * FR.uniform(1.05, 1.4)
        bmesh.ops.create_icosphere(bmf, subdivisions=1, radius=FR.uniform(.06, .14), matrix=Matrix.Translation(q) @ Matrix.Diagonal((1, 1, .12, 1)))
    for k in range(7):                      # 下游拖尾
        t = FR.uniform(0, 1)
        q = Vector((c.x, c.y, wz + .01)) + fl * s_ * (1 + t * 3.5) + Vector((-fl.y, fl.x, 0)) * FR.uniform(-.5, .5) * s_ * (1 - t * .5)
        bmesh.ops.create_icosphere(bmf, subdivisions=1, radius=FR.uniform(.05, .12) * (1 - t * .6), matrix=Matrix.Translation(q) @ Matrix.Rotation(math.atan2(fl.y, fl.x), 4, 'Z') @ Matrix.Diagonal((2.2, 1, .1, 1)))
_wd = poly_d(WEIR[0], WEIR[1], CREEK)
for k in range(60):                         # 石堰下方
    q = Vector((WEIR[0] + FR.uniform(-4.5, 4.5), WEIR[1] - FR.uniform(.2, 2.5), gh(WEIR[0], WEIR[1]) + 1.05 - .15))
    bmesh.ops.create_icosphere(bmf, subdivisions=1, radius=FR.uniform(.1, .25), matrix=Matrix.Translation(q) @ Matrix.Diagonal((1.6, 1, .15, 1)))
from_bm(bmf, 'V_Foam', M_FOAM)
_wn, _wl = wm.node_tree.nodes, wm.node_tree.links
_wtc = _wn.new('ShaderNodeTexCoord'); _wmp = _wn.new('ShaderNodeMapping'); _wmp.inputs['Scale'].default_value = (1.2, 4.0, 1)
_wl.new(_wtc.outputs['Object'], _wmp.inputs['Vector'])
_wnz = _wn.new('ShaderNodeTexNoise'); _wnz.inputs['Scale'].default_value = 2.5; _wnz.inputs['Detail'].default_value = 8; _wl.new(_wmp.outputs['Vector'], _wnz.inputs['Vector'])
_wbp = _wn.new('ShaderNodeBump'); _wbp.inputs['Strength'].default_value = .35; _wbp.inputs['Distance'].default_value = .05
_wl.new(_wnz.outputs['Fac'], _wbp.inputs['Height']); _wl.new(_wbp.outputs['Normal'], Bw.inputs['Normal'])

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 12/01 洗衣石階：洗衣戶門前，從岸頂往下五階到水邊，水邊一塊洗', len(bpy.data.objects), flush=True)
# ---- 12/01 洗衣石階：洗衣戶門前，從岸頂往下五階到水邊，水邊一塊洗衣石板，旁邊木桶、竹籃 ----
_hy = -36.0
_best = None
for _i in range(len(CREEK) - 1):
    _a, _b = Vector(CREEK[_i]), Vector(CREEK[_i + 1])
    if min(_a.y, _b.y) <= _hy <= max(_a.y, _b.y):
        _t = (_hy - _a.y) / (_b.y - _a.y); _best = (_a.lerp(_b, _t), (_b - _a).normalized())
if _best:
    _c, _dv = _best
    _n = Vector((-_dv.y, _dv.x))
    if _n.x < 0:
        _n = -_n                                   # 指向東岸（洗衣戶那邊）
    _wz = gh(_c.x, _c.y) + 1.05
    _ang = math.atan2(_n.y, _n.x)
    for k in range(6):
        q = _c + _n * (6.2 - k * .42)
        zt = gh((_c + _n * 6.6).x, (_c + _n * 6.6).y)
        z = zt - (zt - _wz + .05) * (k + 1) / 6
        box('V_WashStep', (q.x, q.y, z - .12), (.5, 1.7, .26), M_ST, (0, 0, _ang), bev=.04); set_attr(ALL[-1], 'tv', lambda co: .45)
    q = _c + _n * 3.3
    box('V_WashSlab', (q.x, q.y, _wz + .04), (1.1, 1.9, .16), M_ST, (0, 0, _ang + .05), bev=.05); set_attr(ALL[-1], 'tv', lambda co: .6)
    qb = _c + _n * 4.0 + Vector((_dv.x, _dv.y)) * .7
    lathe('V_Bucket', [(.2, 0), (.24, .05), (.26, .34), (.27, .36)], (qb.x, qb.y, _wz + .12), M_WD, 18)
    qk = _c + _n * 5.6 - Vector((_dv.x, _dv.y)) * .9
    lathe('V_LaundryBasket', [(.22, 0), (.3, .05), (.34, .3), (.35, .33)], (qk.x, qk.y, gh(qk.x, qk.y)), M_STRAW, 20)
    box('V_Cloth', (qk.x, qk.y, gh(qk.x, qk.y) + .33), (.5, .45, .06), M_CLOTH, bev=.03)
# 草叢：鏡頭附近、草地顏色的地方
RG = random.Random(88)
M_GRASS = bpy.data.materials.new('V_Grass'); _gn, _gl, _gbb = nodes(M_GRASS)
_gtc = _gn.new('ShaderNodeTexCoord'); _gnz = noise_tex(_gn, .3, 3, .5, _gtc.outputs['Object'], _gl)
_gr = ramp(_gn, [(.3, (.06, .10, .02)), (.55, (.14, .2, .04)), (.8, (.3, .3, .08))]); _gl.new(_gnz.outputs['Fac'], _gr.inputs[0])
_gl.new(_gr.outputs['Color'], _gbb.inputs['Base Color']); _gbb.inputs['Roughness'].default_value = .6; _gbb.inputs['Transmission Weight'].default_value = .1


def is_grass(x, y):
    c = ground_col(x, y)
    return c[1] > c[0] and poly_d(x, y, CREEK) > 4.8


cams = {v[0]: v for v in VIEWS}
CAM_OVERRIDE = {'K1': ((-50.5, -41, gh(-50.5, -41) + 1.7), (-28, -15, 3.2), 22), 'P4': ((-17.3, 3.4, 2.2), (0, 0, 6.0), 17)}   # 12/01：鏡頭移到溪邊（設計圖前景是溪水）


print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 12/01 菜園：方塊 VegPlot 換成土畦＋一排排白菜葉菜＋', len(bpy.data.objects), flush=True)
# ---- 12/01 菜園：方塊 VegPlot 換成土畦＋一排排白菜葉菜＋矮竹籬 ----
M_SOIL = mat_simple('V_Soil', [(.3, (.07, .05, .035)), (.7, (.13, .09, .06))], 14, .95, .4)
M_CAB = mat_simple('V_Cabbage', [(.3, (.18, .3, .08)), (.7, (.42, .52, .22))], 8, .5, .2)
VR = random.Random(616)
for o in list(bpy.data.objects):
    if not o.name.startswith('VegPlot'):
        continue
    cx, cy = o.location.x, o.location.y; rz = o.rotation_euler.z; sx, sy = o.dimensions.x, o.dimensions.y
    bpy.data.objects.remove(o, do_unlink=True)
    c_, s__ = math.cos(rz), math.sin(rz)
    def LW(lx, ly):
        return (cx + lx * c_ - ly * s__, cy + lx * s__ + ly * c_)
    nrow = max(2, int(sy / .9))
    bmc_ = bmesh.new()
    for r in range(nrow):
        ly = -sy / 2 + .45 + r * (sy - .9) / max(1, nrow - 1)
        x0, y0 = LW(0, ly); z0 = gh(x0, y0)
        box('V_SoilBed', (x0, y0, z0 + .06), (sx - .4, .6, .18), M_SOIL, (0, 0, rz), bev=.06)
        nplant = int((sx - .6) / .42)
        for k in range(nplant):
            lx = -sx / 2 + .5 + k * .42 + VR.uniform(-.05, .05)
            px, py = LW(lx, ly + VR.uniform(-.06, .06)); pz = z0 + .15
            n = VR.randint(6, 9); rr = VR.uniform(.14, .22)
            for q in range(n):                    # 外圈葉片
                a = q * 2 * math.pi / n + VR.uniform(-.2, .2)
                d = Vector((math.cos(a), math.sin(a), 0)); sd_ = Vector((-d.y, d.x, 0))
                pts_ = [Vector((px, py, pz + .03)), Vector((px, py, pz)) + d * rr * .55 + sd_ * rr * .3 + Vector((0, 0, .12)),
                        Vector((px, py, pz)) + d * rr + Vector((0, 0, .1)), Vector((px, py, pz)) + d * rr * .55 - sd_ * rr * .3 + Vector((0, 0, .12))]
                bmc_.faces.new([bmc_.verts.new(v) for v in pts_])
            bmesh.ops.create_icosphere(bmc_, subdivisions=2, radius=rr * .45, matrix=Matrix.Translation((px, py, pz + .1)) @ Matrix.Diagonal((1, 1, .85, 1)))
    from_bm(bmc_, 'V_Cabbages', M_CAB)
    # 矮竹籬
    for (a_, b_) in (((-sx / 2, -sy / 2), (sx / 2, -sy / 2)), ((sx / 2, -sy / 2), (sx / 2, sy / 2)), ((sx / 2, sy / 2), (-sx / 2, sy / 2)), ((-sx / 2, sy / 2), (-sx / 2, -sy / 2))):
        A_, B_ = Vector(LW(*a_)), Vector(LW(*b_)); L_ = (B_ - A_).length; n_ = int(L_ / .18)
        for k in range(n_ + 1):
            q = A_.lerp(B_, k / max(1, n_)); z0 = gh(q.x, q.y)
            cyl('V_VegPicket', (q.x, q.y, z0 - .05), (q.x, q.y, z0 + .55 + VR.uniform(-.06, .06)), .018, M_STRAW, 6)
        for hz in (.22, .45):
            za, zb = gh(A_.x, A_.y) + hz, gh(B_.x, B_.y) + hz
            cyl('V_VegRail', (A_.x, A_.y, za), (B_.x, B_.y, zb), .02, M_STRAW, 6)
print('STAGE', round(__import__('time').time() - _T0, 1), 'exec(open(A1 + village_team_assets.py,', len(bpy.data.objects), flush=True)
exec(open(A1 + 'village_team_assets.py', encoding='utf-8').read())   # 12/01 協作者模型
import json as _js
for _hr, _pj in HPROPS:      # 12/04 房子上的辣椒、玉米、草藥束、竹簍、竹篩：協作者成品
    if not os.path.exists(_pj):
        continue
    bpy.context.view_layer.update()
    _HM = Matrix.Translation(_hr.location) @ Matrix.Rotation(_hr.rotation_euler.z, 4, 'Z')
    for _rel, _loc, _rz, _s, _tl in _js.load(open(_pj)):
        _r = place_asset(_rel, (0, 0, 0), 0, 1, tag='HPROP')
        if _r:
            _r.matrix_world = _HM @ Matrix.Translation(_loc) @ Matrix.Rotation(_rz, 4, 'Z') @ Matrix.Rotation(_tl, 4, 'X') @ Matrix.Scale(_s, 4)
print('HPROPS', len(HPROPS), flush=True)
print('STAGE', round(__import__('time').time() - _T0, 1), 'exec(open(A1 + village_fields_yard.py,', len(bpy.data.objects), flush=True)
exec(open(A1 + os.environ.get('A1_FIELDS', 'village_fields_yard.py'), encoding='utf-8').read())   # 12/01 稻田、藥田畦、演武場
# 12/07：FLD / HRB = 稻田、藥田近景檢查鏡頭（看 field_lib 換上去的效果）
if FIELD_SPOTS:
    _f = max(FIELD_SPOTS, key=lambda f: f[3] * f[4]); cams['FLD'] = (None, None, (_f[0] - _f[3] * .55, _f[1] - _f[4] * .9, _f[2] + 2.2), (_f[0], _f[1], _f[2] + .3), 30)
if HERB_SPOTS:
    _h = HERB_SPOTS[0]; cams['HRB'] = (None, None, (_h[0] - 2.5, _h[1] - 3.0, _h[2] + 1.6), (_h[0], _h[1], _h[2] + .2), 32)
exec(open(A1 + 'village_greenery.py', encoding='utf-8').read())   # 12/01 晚 綠化、溪水、路面（核心組）
print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 12/01 民居巷、主路的生活物件：每棟房子側牆靠前的牆角一堆柴（', len(bpy.data.objects), flush=True)
# ---- 12/01 民居巷、主路的生活物件：每棟房子側牆靠前的牆角一堆柴（有的加小棚），門口兩旁竹簍、陶甕、竹篩 ----
PR_ = random.Random(404)


def H2W(h, lx, ly):
    x, y, w, d, st, f, tag = h
    rot = math.atan2(f[1] - y, f[0] - x) + math.pi / 2; c, s_ = math.cos(rot), math.sin(rot)
    return Vector((x + lx * c - ly * s_, y + lx * s_ + ly * c)), rot


def woodpile(h, sideL):
    x, y, w, d, st, f, tag = h
    sx = sideL * (w / 2 + .45)
    rows, cols = PR_.randint(6, 10), PR_.randint(5, 8)
    base, rot = H2W(h, sx, -d / 2 + .3)
    z0 = gh(base.x, base.y)
    for r in range(rows):
        for c_ in range(cols):
            if r > rows - 3 and PR_.random() < .35:
                continue
            lx = sx + sideL * (-.3 + c_ * .15 + (.075 if r % 2 else 0)) * .0 + (c_ - cols / 2) * .0
            ly0 = -d / 2 + .1 + c_ * .16 + (.08 if r % 2 else 0)
            a_, _ = H2W(h, sx - .35, ly0); b_, _ = H2W(h, sx + .35, ly0)
            rr = .07 + PR_.uniform(-.015, .015)
            zz = z0 + .08 + r * .14
            cyl('V_Log', (a_.x + PR_.uniform(-.05, .05), a_.y, zz), (b_.x + PR_.uniform(-.05, .05), b_.y, zz), rr, M_LOG, 8)
    if PR_.random() < .6:   # 小棚
        for ly in (-d / 2 + .05, -d / 2 + .1 + cols * .16):
            p_, _ = H2W(h, sx + sideL * .45, ly); cyl('V_ShedPost', (p_.x, p_.y, z0), (p_.x, p_.y, z0 + rows * .14 + .35), .05, M_WD, 8)
        c0, _ = H2W(h, sx, -d / 2 + .1 + cols * .08)
        box('V_ShedRoof', (c0.x, c0.y, z0 + rows * .14 + .45), (1.2, cols * .16 + .5, .06), M_WD2, (0, 0, rot))


def door_props(h):
    x, y, w, d, st, f, tag = h
    for k in range(PR_.randint(2, 4)):
        lx = PR_.choice((-1, 1)) * PR_.uniform(.9, w / 2 - .4); ly = -d / 2 - PR_.uniform(.35, .7)
        p_, rot = H2W(h, lx, ly); z0 = gh(p_.x, p_.y)
        t = PR_.random(); sc_ = PR_.uniform(.75, 1.2)
        if t < .4:
            lathe('V_Jar', [(.13 * sc_, 0), (.26 * sc_, .12 * sc_), (.3 * sc_, .36 * sc_), (.22 * sc_, .6 * sc_), (.15 * sc_, .66 * sc_), (.16 * sc_, .72 * sc_)], (p_.x, p_.y, z0), M_POT)
        elif t < .75:
            lathe('V_Basket', [(.16 * sc_, 0), (.22 * sc_, .05), (.26 * sc_, .36 * sc_), (.27 * sc_, .4 * sc_)], (p_.x, p_.y, z0), M_STRAW, 18)
        else:
            _n = Euler((math.radians(78), 0, rot)).to_matrix() @ Vector((0, 0, 1)); _c = Vector((p_.x, p_.y, z0 + .44)); cyl('V_Sieve', _c - _n * .02, _c + _n * .02, .42, M_STRAW, 28)


for i_, h in enumerate(HOUSES):
    hid = f'H{i_ + 1:02d}'
    if hid in ('H18',):
        continue
    if i_ % 3 != 1:
        woodpile(h, 1 if (i_ % 2) else -1)
    door_props(h)

print('STAGE', round(__import__('time').time() - _T0, 1), 'groundcover', len(bpy.data.objects), flush=True)
# 12/01 第二版地被：使用者「草太尖太整齊」→ 矮、彎、密的細草為底，混闊葉草（車前草那種貼地蓮座）、
#   三葉草小片、零星白黃紫小野花；少數高一點的草叢；每片葉子自己的深淺（頂點屬性 tv）
_gat = _gn.new('ShaderNodeAttribute'); _gat.attribute_name = 'tv'
_gmx = _gn.new('ShaderNodeMath'); _gmx.operation = 'ADD'; _gl.new(_gnz.outputs['Fac'], _gmx.inputs[0]); _gl.new(_gat.outputs['Fac'], _gmx.inputs[1])
_gmx2 = _gn.new('ShaderNodeMath'); _gmx2.operation = 'MULTIPLY'; _gmx2.inputs[1].default_value = .5; _gl.new(_gmx.outputs[0], _gmx2.inputs[0])
_gl.new(_gmx2.outputs[0], _gr.inputs[0])
_gr.color_ramp.elements[0].color = (.05, .085, .02, 1); _gr.color_ramp.elements[1].color = (.13, .17, .045, 1); _gr.color_ramp.elements[2].color = (.32, .30, .1, 1)
exec(open(A1 + 'village_ground.py', encoding='utf-8').read())   # 12/04 草地第三版（實例）

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 6b. 方塊樹、方塊山、方塊竹林、方塊木平台換掉：竹叢用 a1_b', len(bpy.data.objects), flush=True)
# ---- 6b. 方塊樹、方塊山、方塊竹林、方塊木平台換掉：竹叢用 a1_bamboo.blend；遠山用起伏的森林山圈 ----
spots = []
for o in list(bpy.data.objects):
    if o.name.startswith(('BambooTop', 'TTrunk')):
        spots.append((o.location.x, o.location.y))
    if o.name.startswith(('Bamboo', 'BambooTop', 'TTrunk', 'Icosphere', 'Mountain', 'Dock', 'SteppingPlank', 'Chimney', 'DryRack')):
        bpy.data.objects.remove(o, do_unlink=True)
BB = A1 + 'a1_bamboo.blend'
if os.path.exists(BB):
    with bpy.data.libraries.load(BB, link=False) as (src, dst):
        dst.objects = list(src.objects)
    clumps = [o for o in dst.objects if o is not None and o.parent is None and o.name.startswith('Bamboo_Clump')]
    BR = random.Random(77)
    for k, (x, y) in enumerate(spots):
        for j in range(2 if math.hypot(x, y + 40) > 110 else 1):
            sx, sy = x + BR.uniform(-3, 3) * j, y + BR.uniform(-3, 3) * j
            src_ = BR.choice(clumps)
            e = bpy.data.objects.new(f'V_Bamboo{k}_{j}', None); sc.collection.objects.link(e)
            for ch in src_.children:
                c2 = ch.copy(); sc.collection.objects.link(c2); c2.parent = e
            e.location = (sx, sy, gh(sx, sy) - .1); e.rotation_euler.z = BR.uniform(0, 6.28); s_ = BR.uniform(.95, 1.35); e.scale = (s_, s_, s_)
    print('BAMBOO', len(spots))
# 遠山：從村子中心 230 m 起，往外升到 200+ m，樹林材質
bh = bmesh.new(); NA, NR = 720, 110; G_ = []
def _ss(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def _rdg(x, y, f, s_):      # 有稜線的山：幾層稜線疊起來，越高的地方細節越多
    q = Vector((x * f, y * f, s_)); q += Vector((noise.noise(q * 1.3 + Vector((9, 2, 4))), noise.noise(q * 1.3 + Vector((3, 7, 1))), 0)) * .55; v, a, w = 0, 1, 1
    for k in range(5): n_ = (1 - abs(noise.noise(q) * 1.55)); n_ = max(0, n_) ** 2 * w; v += n_ * a; w = min(1, n_ * 1.3 + .15); a *= .5; q = q * 2.07 + Vector((5.1, 1.7, 0))
    return v / 1.75
for j in range(NR + 1):
    r_ = 230 + 1500 * (j / NR) ** 1.35; row = []
    for i in range(NA):
        a_ = 2 * math.pi * i / NA
        x_, y_ = r_ * math.cos(a_), r_ * math.sin(a_) - 40
        h_ = _ss(230, 460, r_) * (14 + 62 * _rdg(x_, y_, .0046, 1.2)) + _ss(480, 900, r_) * (20 + 150 * _rdg(x_, y_, .0031, 5.4)) + _ss(950, 1500, r_) * (30 + 270 * _rdg(x_, y_, .0021, 8.8))   # 近矮遠高，一層一層
        row.append(bh.verts.new((x_, y_, h_ + 2 * _ss(230, 260, r_) - .3)))
    G_.append(row)
for j in range(NR):
    for i in range(NA):
        bh.faces.new((G_[j][i], G_[j][(i + 1) % NA], G_[j + 1][(i + 1) % NA], G_[j + 1][i]))
hmat = bpy.data.materials.new('V_HillForest'); HN, HL, hb = nodes(hmat)
htc = HN.new('ShaderNodeTexCoord'); hv = HN.new('ShaderNodeTexVoronoi'); hv.inputs['Scale'].default_value = .12; HL.new(htc.outputs['Object'], hv.inputs['Vector'])
hr = ramp(HN, [(0, (.02, .04, .012)), (1, (.09, .13, .045))]); HL.new(hv.outputs['Distance'], hr.inputs[0]); HL.new(hr.outputs['Color'], hb.inputs['Base Color'])
hbp = HN.new('ShaderNodeBump'); hbp.inputs['Strength'].default_value = 1; HL.new(hv.outputs['Distance'], hbp.inputs['Height']); HL.new(hbp.outputs[0], hb.inputs['Normal'])
ho = from_bm(bh, 'V_Hills', hmat)
for pl in ho.data.polygons:
    pl.use_smooth = True

exec(open(A1 + 'village_env.py', encoding='utf-8').read())   # 12/04 樹林、竹林、遠山
for o in list(bpy.data.objects):      # 配置圖留下來的方塊磨坊、方塊水車
    if o.name.split('.')[0] in ('H_base', 'H_door', 'H_roof', 'H_wall', 'WaterWheel') and math.hypot(o.location.x - MILL[0], o.location.y - MILL[1]) < 14:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
_ns = dict(globals()); exec(open(A1 + 'village_road.py', encoding='utf-8').read() + chr(10) + open(A1 + 'village_water.py', encoding='utf-8').read(), _ns)   # 12/05 土路、溪水、溪岸石牆、遠山
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(('Lamp', 'LampCap', 'Platform', 'StepS', 'StepN', 'Bench', 'Weir', 'SlabBridge')) and not o.name.startswith('LampHead'):
        o.data.materials.clear(); o.data.materials.append(M_ST)
        if o.data.attributes.get('tv') is None:
            set_attr(o, 'tv', lambda co: .5)

print('STAGE', round(__import__('time').time() - _T0, 1), '# ---- 7. 光：設計圖的金黃色午後斜陽（逆光、從溪的上游方向照過來）＋暖', len(bpy.data.objects), flush=True)
# ---- 7. 光：設計圖的金黃色午後斜陽（逆光、從溪的上游方向照過來）＋暖色天空＋薄霧 ----
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 8.0; sun.data.color = (1, .92, .78); sun.data.angle = math.radians(1.0)   # 12/01 晚：使用者要白天，看得清楚
sun.rotation_euler = (math.radians(40), 0, math.radians(25))   # 白天：太陽高、從南偏東照向北（P1、E1 順光）
w = sc.world; bgn = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
sky = w.node_tree.nodes.new('ShaderNodeTexGradient'); tcw = w.node_tree.nodes.new('ShaderNodeTexCoord')
sep = w.node_tree.nodes.new('ShaderNodeSeparateXYZ'); w.node_tree.links.new(tcw.outputs['Generated'], sep.inputs[0])
cr = w.node_tree.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .5; cr.color_ramp.elements[0].color = (.78, .86, .95, 1)
cr.color_ramp.elements[1].position = .62; cr.color_ramp.elements[1].color = (.38, .58, .88, 1)
w.node_tree.links.new(sep.outputs['Z'], cr.inputs[0]); w.node_tree.links.new(cr.outputs['Color'], bgn.inputs['Color'])
bgn.inputs['Strength'].default_value = 1.6
bpy.ops.mesh.primitive_cube_add(size=1, location=(-30, -30, 30)); fog = bpy.context.object; fog.name = 'Haze'; fog.scale = (3600, 3600, 200)
fm = bpy.data.materials.new('Haze'); fm.use_nodes = True
for nd in list(fm.node_tree.nodes):
    if nd.type == 'BSDF_PRINCIPLED':
        fm.node_tree.nodes.remove(nd)
vs_ = fm.node_tree.nodes.new('ShaderNodeVolumePrincipled'); vs_.inputs['Density'].default_value = .00032; vs_.inputs['Color'].default_value = (.86, .9, .96, 1); vs_.inputs['Anisotropy'].default_value = .1
fm.node_tree.links.new(vs_.outputs['Volume'], next(nd for nd in fm.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL').inputs['Volume'])
fog.data.materials.append(fm)
sc.cycles.samples = 48 if QUICK else 160
sc.cycles.volume_step_rate = 4
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.exposure = .45; sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass

bpy.context.view_layer.update(); _ns = dict(globals()); exec(open(A1 + 'village_polish.py', encoding='utf-8').read(), _ns)   # 12/05 第二輪：攤子、草地、遠山、空氣層

if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUTV + 'A1_village.blend', compress=False); print('SAVED SCENE', flush=True)
for code in ONLY:
    if code in cams:
        v = list(cams[code])
        if code in CAM_OVERRIDE:
            v[2], v[3], v[4] = CAM_OVERRIDE[code]
        bpy.ops.object.camera_add(location=v[2]); c = bpy.context.object; c.data.lens = v[4]; c.data.clip_end = 3000
        c.rotation_euler = (Vector(v[3]) - Vector(v[2])).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
        sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
        sc.render.filepath = OUTV + f'A1_village_{code}.png'
        bpy.ops.render.render(write_still=True)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUTV + 'A1_village.blend')
print('VILLAGE DONE')
