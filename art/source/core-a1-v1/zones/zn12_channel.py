# QS04 石砌水渠（核心組 12/15 接手）：內寬 1.0 m、深 0.6 m、壁厚 0.35 m、每段 4 m
# 直 2、彎 30° 左右各 1、出水口 1、過路石板蓋 1；壁是一層層長短不一的方石錯縫砌，壁頂一排長條石可以踩，內壁水線一圈苔，石縫有小草
# blender -b --factory-startup -P zn12_channel.py -- <tag> [save] [norender]
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
from ct_mats import *

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
W_IN, DEPTH, WALL, SEG = 1.0, .6, .35, 4.0

WARM = ((.1, .08, .055), (.31, .26, .19))                      # QS01 的暖色花崗岩
M_WALL = stone('QS04_Wall', WARM, speck=.1, moss=.25, streak=.6)
M_CAP = stone('QS04_Cap', WARM, speck=.1, moss=.12, streak=.3)
M_LOW = mossify(stone('QS04_WetLow', ((.065, .052, .038), (.2, .17, .125)), speck=.08, moss=.4, streak=.2), .7, .3, col=((.025, .032, .01), (.09, .1, .03)))   # 水線以下：濕、深、長苔
M_BED = stone('QS04_Bed', ((.12, .1, .075), (.33, .29, .22)), speck=.08, moss=.1, streak=0)
M_GRASS = leaf_mat('QS04_Grass', (.035, .075, .012), (.10, .17, .03), (.2, .26, .07), 0, .25, .5)


def mud_mat(name, wet=0.0):
    """淤泥：乾的有龜裂（Voronoi 裂縫）、顏色偏黃灰；濕的深、亮"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 5
    vo.inputs['Randomness'].default_value = 1.0
    pos = N.new('ShaderNodeTexCoord').outputs['Object']
    wp = N.new('ShaderNodeVectorMath'); wp.operation = 'ADD'; L.new(pos, wp.inputs[0])            # 裂縫彎彎曲曲、大小不一
    dn = N.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 3; L.new(pos, dn.inputs['Vector'])
    sc_ = N.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs['Scale'].default_value = .12
    L.new(dn.outputs['Color'], sc_.inputs[0]); L.new(sc_.outputs[0], wp.inputs[1]); L.new(wp.outputs[0], vo.inputs['Vector'])
    crack = mth(N, L, 'MULTIPLY', mask(N, L, vo.outputs['Distance'], .022, .0), mask(N, L, nz(N, L, 1.5, 3, .5), .38, .5))
    g = nz(N, L, 4, 6, .6)
    dry = ramp(N, L, g, [(.35, (.12, .095, .065)), (.65, (.23, .19, .135))])
    wetc = ramp(N, L, g, [(.35, (.05, .042, .03)), (.65, (.1, .085, .06))])
    c = mix(N, L, wet, dry, wetc)
    c = mix(N, L, mth(N, L, 'MULTIPLY', crack, 1 - wet), c, (.03, .025, .02))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .9 - .6 * wet
    L.new(bump(N, L, mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', crack, -1), mth(N, L, 'MULTIPLY', g, .3)), .6, .02), B.inputs['Normal'])
    return m


M_MUD = mud_mat('QR03_MudDry', 0.0)
M_MUDW = mud_mat('QR03_MudWet', .85)
M_NEW = stone('QR09_NewStone', ((.3, .26, .2), (.64, .58, .47)), speck=.12, moss=0, streak=0)    # 新補的石頭：剛開的、淺、沒苔


def mud_fill(name, pts, rr, prof):
    """渠裡的淤泥：prof(v, s) 回傳泥面高度（v＝橫向 -0.5..0.5，s＝沿渠公尺）"""
    _, _, tot = at(pts, 0)
    bm = bmesh.new(); grid = []
    NS, NV = int(tot / .05), 24
    for i in range(NS + 1):
        sS = tot * i / NS; c, tg, _ = at(pts, sS); nrm = Vector((-tg.y, tg.x, 0)); row = []
        for j in range(NV + 1):
            v = j / NV - .5
            z = prof(v, sS) + .02 * fb(Vector((sS * 2, v * 3, 0)), 1, 3)
            row.append(bm.verts.new(c + nrm * v * (W_IN + .02) + Vector((0, 0, z))))
        grid.append(row)
    for i in range(NS):
        for j in range(NV):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    return mesh_obj(bm, name, M_MUD)


def path(kind):
    """渠中心線：(點, 切線)；彎段 30° 用圓弧"""
    pts = []
    for i in range(41):
        t = i / 40
        if kind in ('bendL', 'bendR'):
            ang = math.radians(30) * t * (1 if kind == 'bendL' else -1); R_ = SEG / math.radians(30)
            sgn = 1 if kind == 'bendL' else -1
            p = Vector((R_ * math.sin(abs(ang)), sgn * R_ * (1 - math.cos(ang)), 0)); tg = Vector((math.cos(ang), math.sin(ang), 0))
        else:
            p = Vector((SEG * t, 0, 0)); tg = Vector((1, 0, 0))
        pts.append((p, tg))
    return pts


def at(pts, s):
    """沿中心線走 s 公尺的位置和切線"""
    L = [0]
    for i in range(1, len(pts)): L.append(L[-1] + (pts[i][0] - pts[i - 1][0]).length)
    s = max(0, min(L[-1] - 1e-6, s))
    i = max(k for k in range(len(L)) if L[k] <= s); i = min(i, len(pts) - 2)
    f = (s - L[i]) / max(L[i + 1] - L[i], 1e-6)
    return pts[i][0].lerp(pts[i + 1][0], f), pts[i][1].lerp(pts[i + 1][1], f).normalized(), L[-1]


def place_stone(name, size, mat, c, tg, rr, res=.035, tilt=.02):
    o = cut_stone(name, size, mat, seed=rr.uniform(1, 99), chip=rr.uniform(.7, 1.3), res=res)
    o.location = c
    o.rotation_euler = (rr.uniform(-tilt, tilt), rr.uniform(-tilt, tilt), math.atan2(tg.y, tg.x) + rr.uniform(-tilt, tilt))
    return o


def walls(name, pts, rr, outlet=False):
    objs = []
    _, _, tot = at(pts, 0)
    for side in (-1, 1):
        z = 0; row = 0
        while z < DEPTH - .05:                                     # 一層層錯縫砌，每層高低不同
            h = rr.uniform(.15, .22) if z + .22 < DEPTH else DEPTH - z
            s = -rr.uniform(0, .25) if row % 2 else 0
            while s < tot:
                L_ = rr.uniform(.3, .62); s2 = min(tot, s + L_); Lc = s2 - max(s, 0)
                if Lc > .08:
                    c, tg, _ = at(pts, (max(s, 0) + s2) / 2)
                    nrm = Vector((-tg.y, tg.x, 0)) * side
                    dpt = rr.uniform(.26, .34)
                    pos = c + nrm * (W_IN / 2 + dpt / 2 + rr.uniform(-.012, .012)) + Vector((0, 0, z + h / 2 - DEPTH))
                    objs.append(place_stone(f'{name}_w', (Lc - .012, dpt, h - .01), M_LOW if z < .28 else M_WALL, pos, tg, rr))
                s = s2
            z += h; row += 1
        s = -rr.uniform(0, .3)                                     # 壁頂：一排長條石，比壁寬一點點、可以踩
        while s < tot:
            L_ = rr.uniform(.5, .95); s2 = min(tot, s + L_); Lc = s2 - max(s, 0)
            if Lc > .12:
                c, tg, _ = at(pts, (max(s, 0) + s2) / 2); nrm = Vector((-tg.y, tg.x, 0)) * side
                pos = c + nrm * (W_IN / 2 + WALL / 2 + rr.uniform(-.02, .02)) + Vector((0, 0, rr.uniform(.04, .07)))
                objs.append(place_stone(f'{name}_cap', (Lc - .015, WALL + rr.uniform(.02, .06), rr.uniform(.1, .14)), M_CAP, pos, tg, rr, res=.03))
            s = s2
    return objs


def bed(name, pts, rr, mud=0.0):
    """渠底：一層扁的卵石鋪底，石縫裡積一點砂"""
    objs = []
    _, _, tot = at(pts, 0)
    bm = bmesh.new()
    for i in range(len(pts) - 1):
        for (a, ta), (b, tb) in ((pts[i], pts[i + 1]),):
            na, nb = Vector((-ta.y, ta.x, 0)), Vector((-tb.y, tb.x, 0))
            vs = [bm.verts.new(a - na * .52 + Vector((0, 0, -DEPTH))), bm.verts.new(a + na * .52 + Vector((0, 0, -DEPTH))),
                  bm.verts.new(b + nb * .52 + Vector((0, 0, -DEPTH))), bm.verts.new(b - nb * .52 + Vector((0, 0, -DEPTH)))]
            bm.faces.new(vs)
    sand = mesh_obj(bm, name + '_Sand', M_BED); objs.append(sand)
    for k in range(int(tot * 26)):
        s = rr.uniform(0, tot); c, tg, _ = at(pts, s); nrm = Vector((-tg.y, tg.x, 0))
        sz = rr.uniform(.04, .1) if rr.random() < .7 else rr.uniform(.12, .2)
        st = rock(f'{name}_peb', (sz, sz * rr.uniform(.7, 1), sz * rr.uniform(.5, .75)), M_BED, seed=rr.randrange(999), round_=.85, cuts=4, crack=.2, sub=3)
        st.location = c + nrm * rr.uniform(-.44, .44) + Vector((0, 0, -DEPTH + sz * .12)); st.rotation_euler.z = rr.uniform(0, 6.3)
        objs.append(st)
    return objs


def grass_joints(name, pts, rr, n=30):
    """石縫裡的小草：壁頂外側、內壁水線上方"""
    gb = LeafBuf(); _, _, tot = at(pts, 0)
    for k in range(n):
        s = rr.uniform(0, tot); c, tg, _ = at(pts, s); side = rr.choice((-1, 1)); nrm = Vector((-tg.y, tg.x, 0)) * side
        if rr.random() < .6:
            p = c + nrm * (W_IN / 2 + WALL + rr.uniform(-.02, .05)) + Vector((0, 0, .02))
        else:
            p = c + nrm * (W_IN / 2 + .02) + Vector((0, 0, -rr.uniform(.05, .25)))
        grass(gb, p, rr, h=rr.uniform(.08, .2), n=rr.randint(8, 18), spread=.03, dry=.2, w=.004)
    return [gb.build(name + '_Grass', M_GRASS)]


def segment(name, kind, rr, loc):
    pts = path('bendL' if kind == 'bendL' else 'bendR' if kind == 'bendR' else 'straight')
    objs = walls(name, pts, rr) + bed(name, pts, rr) + grass_joints(name, pts, rr, 60 if kind in ('silted', 'blocked') else 30)
    if kind in ('silted', 'halfclear', 'blocked'):                    # QR03：淤住的水渠
        if kind == 'silted':
            prof = lambda v, s_: -.1 - .04 * (1 - 4 * v * v)
        elif kind == 'halfclear':                                     # 一半挖開見底、一半還是泥；泥坡上一道道鋤頭痕
            prof = lambda v, s_: -.12 - .04 * (1 - 4 * v * v) if s_ > 2.0 + .25 * math.sin(v * 5) else max(-DEPTH + .03, -.12 - (2.0 - s_) * .9) - .025 * max(0, math.sin(s_ * 28)) * (s_ < 2.0)
        else:                                                         # 渠口被泥和枯枝堵住：進水那端泥高、往後慢慢低
            prof = lambda v, s_: -.02 - .35 * min(1, s_ / 3.2) - .03 * (1 - 4 * v * v)
        mf = mud_fill(name + '_Mud', pts, rr, prof); objs.append(mf)
        if kind == 'halfclear':                                       # 挖開那段：濕泥
            mf.data.materials.append(M_MUDW)
            for poly in mf.data.polygons:
                if poly.center.x < 1.9: poly.material_index = 1
        ws = [o for o in objs if o.name.startswith(name + '_w') and o.location.z > -.32]
        for o in rr.sample(ws, 3):                                    # 幾塊壁石鬆掉往渠裡倒
            nrm = Vector((-math.sin(o.rotation_euler.z), math.cos(o.rotation_euler.z), 0))
            side = 1 if nrm.dot(o.location - Vector((o.location.x, 0, 0))) > 0 else -1
            o.location -= nrm * side * .18 + Vector((0, 0, .12)); o.rotation_euler.x += side * rr.uniform(.35, .6)
        if kind == 'blocked':                                         # 卡在渠口的枯枝
            _s = open(OUT + 'zn07_driftwood.py', encoding='utf-8').read()
            if 'limb' not in globals(): exec(_s[_s.index('def drift_mat'):_s.index("M_DW = drift_mat")], globals())
            md = globals().get('_MDW') or drift_mat('QR03_Twig', 1.0, .1); globals()['_MDW'] = md
            for k in range(7):
                a = Vector((rr.uniform(0, 1.2), rr.uniform(-.6, .6), -.02)); d = Vector((rr.uniform(-.3, 1), rr.uniform(-1, 1), rr.uniform(-.05, .15))).normalized()
                objs.append(limb(f'{name}_twig{k}', [a, a + d * .35, a + d * rr.uniform(.6, 1.1)], rr.uniform(.02, .04), .01, md, rr, amp=.004, step=.015, NU=16))
    if kind == 'patched':                                            # QR09：修好的水渠，換上幾塊新開的淺色石頭
        ws = [o for o in objs if o.name.startswith((name + '_w', name + '_cap'))]
        for o in rr.sample(ws, len(ws) // 5):
            o.data.materials[0] = M_NEW
    if kind == 'outlet':                                            # 出水口：末端兩邊壁往外張，底下一片護坦大石，水往溪裡落
        for side in (-1, 1):                                        # 翼牆：接著渠壁往外張開，越外越矮
            for k in range(2):
                for course in range(3 - k):
                    pos = Vector((SEG + .22 + k * .4, side * (W_IN / 2 + .2 + k * .2), -DEPTH + .1 + course * .2))
                    objs.append(place_stone(f'{name}_wing', (.42 - .02 * course, .32, .19), M_WALL if course else M_LOW, pos, Vector((math.cos(side * .45), math.sin(side * .45), 0)), rr))
        for k in range(9):
            sz = rr.uniform(.25, .45)
            st = rock(f'{name}_apron', (sz, sz * .8, sz * .35), M_LOW, seed=rr.randrange(999), round_=.6, cuts=5, sub=4)
            st.location = (SEG + .3 + rr.uniform(0, .8), rr.uniform(-.7, .7), -DEPTH - .08); objs.append(st)
    if kind == 'cover':                                             # 過路石板蓋：兩三塊厚石板橫跨渠上，人和牛車可以過
        for k, w_ in enumerate((.55, .5, .6)):
            pos = Vector((1.3 + k * .58, 0, .14))
            objs.append(place_stone(f'{name}_slab', (w_ - .02, W_IN + 2 * WALL + .1, .16), M_CAP, pos, Vector((1, 0, 0)), rr, res=.03, tilt=.01))
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for o in objs: o.parent = root
    root.location = loc
    return root


rr = random.Random(404)
segment('QS04a_Straight_A', 'straight', rr, (0, 0, 0))
segment('QS04b_Straight_B', 'straight', rr, (0, 2.6, 0))
segment('QS04c_Bend30_L', 'bendL', rr, (5.5, 2.6, 0))
segment('QS04d_Bend30_R', 'bendR', rr, (5.5, -1.2, 0))
segment('QS04e_Outlet', 'outlet', rr, (0, -2.8, 0))
segment('QS04f_SlabCover', 'cover', rr, (0, -5.4, 0))
if 'states' in AV:
    segment('QR03a_Silted', 'silted', rr, (11, 2.6, 0))
    segment('QR03b_HalfCleared', 'halfclear', rr, (11, 0, 0))
    segment('QR03c_Blocked', 'blocked', rr, (11, -2.6, 0))
    segment('QR09a_Patched', 'patched', rr, (11, -5.4, 0))

tot = {}
for o in sc.objects:
    if o.type == 'MESH': tot[o.parent.name] = tot.get(o.parent.name, 0) + len(o.data.polygons) * 2
print('TRIS', tot)
if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN12_Channel_{TAG}.blend')
if 'norender' not in AV:
    # 地面：挖出渠的位置（簡單用幾塊高出來的土台夾住渠，看起來像埋在地裡）
    bpy.ops.mesh.primitive_plane_add(size=60, location=(3, 0, -DEPTH - .05)); gp = bpy.context.object
    gm = bpy.data.materials.new('G'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.14, .11, .08, 1)
    gp.data.materials.append(gm)
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 4.5; sun.data.color = (1, .95, .86); sun.data.angle = .012; sun.rotation_euler = (math.radians(47), 0, math.radians(-34))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception: pass
    sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    VIEWS = {'A': ((4.5, -11.5, 6.5), (4.2, -1.2, -.4), 28), 'B': ((-1.2, .9, .9), (2.0, 0, -.5), 30),
                               'C': ((6.4, -3.6, 1.6), (4.3, -3.6, -.6), 30)}
    if 'states' in AV:
        VIEWS = {'S': ((13, -10.5, 6.0), (13, -1.4, -.4), 28), 'T': ((10.2, -1.5, 1.4), (12.6, .2, -.4), 30), 'U': ((10.0, -4.0, 1.2), (12.0, -2.7, -.3), 30)}
    for k, (loc, tg, lens) in VIEWS.items():
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn12_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN12 DONE')
