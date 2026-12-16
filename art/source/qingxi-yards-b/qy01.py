# QY01 豬圈（工作包 2026-12-07 B QY01，12/15 B 包，joshsu54）
#   QY01a：暖灰褐花崗岩亂石矮牆（2.5 × 2 m、牆高 0.9 m）＋後半一片單坡茅草頂（後高前低），正面一扇舊木板小柵門。
#          裡面被踩爛的泥地和稻草，後半屋頂下鋪一層乾草；左牆邊一條長石槽（槽邊磨亮），牆外一個舊木餿水桶。沒有動物。
#   原點：底部中心、z = 0 在地面；正面（柵門）朝 −Y。
#   blender -b -P art/source/qingxi-yards-b/qy01.py -- look=<資料夾> tag=r1 [clay] [samples=96]
#   blender -b -P art/source/qingxi-yards-b/qy01.py -- build          烘貼圖、LOD、碰撞、匯出到 art/exports/qingxi-yards-b/QY01a_PigPen/
import bpy, bmesh, os, sys, math, random
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qy_common as Q
from qy_common import K, arg, AV

SID, VER = 'QY01a_PigPen', arg('ver', 'v001')
Q.clear()
R = random.Random(101)

W2, D2, WH, T = 1.25, 1.0, .90, .34          # 半寬、半深、牆高、牆厚
GATE = .37                                     # 柵門洞半寬（含門柱）
YF, YB = .0, .83                               # 屋頂前、後柱的 y（柱子立在牆頂；屋頂蓋住後面六成，前段泥地和石槽露天）
HF, HB = 1.36, 1.92                             # 前、後柱頂高
PX = 1.25 - .34 / 2                             # 柱子在兩側牆的中線上
SLP = (HB - HF) / (YB - YF)

# ---------- 材質 ----------
GR = Q.granite('QY01_Granite', moss=.6, reach=.1, lichen=.12, pale=.15, speck=.1, cavity=.85, mcol=((.020, .032, .008), (.085, .105, .028)))
TR = Q.granite('QY01_TroughStone', cols=((.10, .088, .068), (.29, .255, .20)), moss=.35, reach=.05, lichen=.15, splash=.2, grain=120, streak=.2)
MO = Q.mortar('QY01_Mortar')
TH = Q.thatch('QY01_Thatch', age=1.4, axis='Y')
THS = Q.thatch('QY01_ThatchStrand', age=1.4, axis='Y', under_amt=0)          # 散出來的草莖（只看預覽用；烘的時候 UV 指到屋面）
THX = Q.thatch('QY01_ThatchRoll', age=1.5, axis='X')
STR = Q.straw_mat('QY01_Straw', wet=.03)
MUD = Q.mud_floor('QY01_Mud')
SW = Q.swill('QY01_Swill')
WZ = Q.wood('QY01_WoodZ', 'Z', Q.WOOD_OLD, 1.3, damp=.35, moss=.25)
WX = Q.wood('QY01_WoodX', 'X', Q.WOOD_OLD, 1.3, damp=.2)
WY = Q.wood('QY01_WoodY', 'Y', Q.WOOD_OLD, 1.3)
BKT = Q.wood('QY01_Bucket', 'Z', Q.WOOD_WET, 1.0, damp=.25, moss=.15)
WGZ = Q.wood('QY01_GateWoodZ', 'Z', Q.WOOD_OLD, 1.5, damp=.3, moss=.12)            # 柵門自己的木材質（上面有釘鏽）
WGX = Q.wood('QY01_GateWoodX', 'X', Q.WOOD_OLD, 1.4, damp=.2)
FE = Q.rust_iron('QY01_Iron')
RP = Q.rope_mat('QY01_Rope')


# ---------- 石牆：一層一層砌，錯縫、大小不一（底下大、上面小），石縫裡塞小石，中間是泥灰心 ----------
def _clip(seg, gaps):
    for g0, g1 in gaps:                                                          # 門洞兩邊切齊
        if seg[0] < g0 < seg[1]: seg = (seg[0], g0)
        if seg[0] < g1 < seg[1]: seg = (g1, seg[1])
    return seg


def wall_run(bm, tv, a0, a1, fixed, axis, seed, gaps=()):
    """axis='x'：沿 x 從 a0 砌到 a1，牆心在 y=fixed；axis='y' 同理。"""
    rr = random.Random(seed)
    rot0 = 0 if axis == 'x' else math.pi / 2
    def put(mid, off, cz, s, **kw):
        c = (mid, fixed + off, cz) if axis == 'x' else (fixed + off, mid, cz)
        n = Q.stone_block(bm, c, s, rr.uniform(0, 99), rot=rot0 + rr.uniform(-.05, .05), **kw)
        tv.extend([rr.random()] * n)
    z = 0.
    course = 0
    joints = []; beds = []
    while z < WH - .2:
        h = rr.uniform(.27, .36) if course == 0 else rr.uniform(.19, .30)          # 塊狀、圓鈍的花崗岩，不是扁石板
        h = min(h, WH - .14 - z)
        a = a0 - (rr.uniform(.06, .16) if course % 2 else 0)
        while a < a1 - .04:
            big = course < 2 and rr.random() < .22
            ln = rr.uniform(.5, .68) if big else rr.uniform(.2, .44)
            seg = _clip((a, min(a1, a + ln)), gaps); a += ln
            if any(g0 < (seg[0] + seg[1]) / 2 < g1 for g0, g1 in gaps) or seg[1] - seg[0] < .08: continue
            gap = rr.uniform(.02, .04)
            L_ = seg[1] - seg[0] - gap
            mid = (seg[0] + seg[1]) / 2 + rr.uniform(-.006, .006)
            joints.append((seg[1], z, h))
            hh = h - rr.uniform(.018, .035)
            cz = z + h / 2 + rr.uniform(-.008, .008)
            kw = dict(ex=rr.uniform(2.5, 3.6), cuts=rr.randint(6, 9), lump=rr.uniform(.045, .075), sub=2 if L_ > .3 else 1)
            if rr.random() < .35 or L_ < .18:                                     # 穿牆石
                put(mid, rr.uniform(-.012, .012), cz, (L_, T * rr.uniform(.94, 1.04), hh), **kw)
            else:                                                                # 內外兩塊
                put(mid, -T * .25 + rr.uniform(-.01, .01), cz, (L_, T * .52, hh), **kw)
                L2 = L_ * rr.uniform(.7, 1.0); m2 = mid + rr.uniform(-.06, .06)
                put(m2, T * .25 + rr.uniform(-.01, .01), cz, (L2, T * .5, hh * rr.uniform(.85, 1)), **kw)
        beds.append(z + h)
        z += h
        course += 1
    # 石縫裡塞的小石片（兩面都有）
    for x, z0, h in joints:
        if rr.random() < .75 and not any(g0 - .03 < x < g1 + .03 for g0, g1 in gaps) and a0 + .05 < x < a1 - .05:
            for side in (-1, 1):
                if rr.random() < .7:
                    put(x + rr.uniform(-.01, .01), side * (T / 2 - .055), z0 + rr.uniform(.25, .75) * h,
                        (rr.uniform(.05, .09), .07, rr.uniform(.04, .07)), ex=3, cuts=3, lump=.05, sub=0, face=.3)
    # 水平灰縫裡塞的扁石片（乾砌牆把上下層墊穩用的）
    for zb in beds:
        for k in range(int((a1 - a0) / .22)):
            x = rr.uniform(a0 + .06, a1 - .06)
            if any(g0 - .04 < x < g1 + .04 for g0, g1 in gaps) or rr.random() < .3: continue
            side = rr.choice((-1, 1))
            put(x, side * (T / 2 - .06), zb + rr.uniform(-.01, .01), (rr.uniform(.07, .14), .08, rr.uniform(.025, .045)),
                ex=3, cuts=3, lump=.05, sub=0, face=.3)
    # 牆頂：一排比較大、比較平的蓋頂石，頂面被磨圓
    a = a0 - .02
    while a < a1 - .05:
        ln = rr.uniform(.28, .5)
        seg = _clip((a, min(a1 + .02, a + ln)), gaps); a += ln
        if any(g0 < (seg[0] + seg[1]) / 2 < g1 for g0, g1 in gaps): continue
        L_ = seg[1] - seg[0] - rr.uniform(.015, .03)
        if L_ < .1: continue
        hh = rr.uniform(.12, .16); top = WH + rr.uniform(-.02, .02)
        put((seg[0] + seg[1]) / 2, rr.uniform(-.02, .02), top - hh / 2, (L_, T * rr.uniform(1.0, 1.1), hh),
            ex=rr.uniform(3.2, 4.0), cuts=rr.randint(3, 5), chop=(.95, 1.25), lump=.03, sub=2, face=.3)


bm = bmesh.new(); tv = []
wall_run(bm, tv, -W2, W2, -D2 + T / 2, 'x', 11, gaps=((-GATE, GATE),))
wall_run(bm, tv, -W2, W2, D2 - T / 2, 'x', 12)
wall_run(bm, tv, -D2 + T * .55, D2 - T * .55, -W2 + T / 2, 'y', 13)
wall_run(bm, tv, -D2 + T * .55, D2 - T * .55, W2 - T / 2, 'y', 14)
walls = K.mesh_obj(bm, 'QY01_Walls', GR); Q.set_attr(walls, 'tv', tv); Q.sharp_by_angle(walls, 38)
def wall_vis_dist(p):                                       # 到最近一個看得到的面：內外牆面、牆頂、門洞兩側、牆兩端
    x, y, z = p
    if z > WH - .2: return 0.                               # 牆頂一層（壓頂石）全部看得到
    d = [0.]
    if abs(y) > D2 - T - .02:                               # 前、後牆
        d += [D2 - abs(y), abs(y) - (D2 - T), W2 - abs(x)] + ([abs(abs(x) - GATE)] if y < 0 else [])
    if abs(x) > W2 - T - .02:                               # 兩側牆
        d += [W2 - abs(x), abs(x) - (W2 - T), D2 - abs(y)]
    return min(max(v, 0.) for v in d[1:]) if len(d) > 1 else 0.
print('CULLED_WALL_FACES', Q.cull_inside(walls, wall_vis_dist, .075, down=True))

# 泥灰心（石縫裡看到的）
def core(name, lo, hi):
    o = Q.box_collider(name, lo, hi); o.data.materials.append(MO)
    for p in o.data.polygons: p.use_smooth = False
    return o
inset = .055                                                 # 泥芯縮到石面後約 8 cm，縫裡是陰影不是平面
cores = [core('QY01_Core_F1', (-W2 + inset, -D2 + inset, -.03), (-GATE - .01, -D2 + T - inset, WH - .1)),
         core('QY01_Core_F2', (GATE + .01, -D2 + inset, -.03), (W2 - inset, -D2 + T - inset, WH - .1)),
         core('QY01_Core_B', (-W2 + inset, D2 - T + inset, -.03), (W2 - inset, D2 - inset, WH - .1)),
         core('QY01_Core_L', (-W2 + inset, -D2 + inset, -.03), (-W2 + T - inset, D2 - inset, WH - .1)),
         core('QY01_Core_R', (W2 - T + inset, -D2 + inset, -.03), (W2 - inset, D2 - inset, WH - .1))]

# ---------- 柵門：兩根門柱、四塊舊木板＋兩道橫檔＋一道斜撐，往裡半開 ----------
gp = []
for sx in (-1, 1):
    gp.append(K.hewn_box('QY01_GatePost', (sx * (GATE + .015), -D2 + T * .5, .52), (.12, .13, 1.04), WGZ, wob=1.2))
ang = math.radians(28)                                   # 鉸鏈在左門柱，往圈裡轉
hx, hy = -GATE + .07, -D2 + T * .5
ca, sa = math.cos(ang), math.sin(ang)
def gate_pt(u, z, d=0.): return (hx + u * ca - d * sa, hy + u * sa + d * ca, z)
gate = []
pw, gap_ = .148, .011
for i in range(4):
    u = .01 + pw / 2 + i * (pw + gap_)
    hgt = .80 - .03 * (i % 2) - (.06 if i == 3 else 0)                       # 右邊那塊被啃短了一截
    o = K.hewn_box('QY01_GatePlank', gate_pt(u, .06 + hgt / 2, .012), (pw, .03, hgt), WGZ, rot=(0, 0, ang), wob=.8)
    tilt, chew = R.uniform(-.05, .05), R.uniform(.0, .025)
    for v in o.data.vertices:
        if v.co.z > hgt / 2 - .03:
            k = (v.co.z - (hgt / 2 - .03)) / .03
            v.co.z -= k * (tilt * v.co.x / (pw / 2) + chew * (1 - (2 * v.co.x / pw) ** 2) + .006 * K.fb(Vector((v.co.x * 40, i, 0)), 1, 2))
            v.co.x *= 1 - .12 * k; v.co.y *= 1 - .2 * k
    gate.append(o)
for z in (.20, .64):
    gate.append(K.hewn_box('QY01_GateRail', gate_pt(.31, z, -.03), (.64, .035, .06), WGX, rot=(0, 0, ang), wob=.8))
br = math.atan2(.44, .52)
gate.append(K.hewn_box('QY01_GateBrace', gate_pt(.31, .42, -.03), (.70, .032, .055), WGX, rot=(0, -br, ang), wob=.8))
for z in (.20, .64):                                       # 鉸鏈：麻繩圈
    gate.append(Q.rope_wrap('QY01_Hinge', (-GATE + .015, -D2 + T * .5, z - .04), (0, 0, 1), .075, 3, .028, RP, .007))
# 手打的方頭鐵釘：橫檔、斜撐釘進每一塊門板（釘頭在橫檔外側），木頭上留鏽暈和往下流的鏽痕
nails, npts = [], []
for i in range(4):
    u = .01 + pw / 2 + i * (pw + gap_)
    zs = [.20, .64] + ([.42 + (u - .31) * (.44 / .52)] if i in (1, 2) else [])
    for z in zs:
        for du in (-.03, .03) if z in (.20, .64) else (0,):
            c_ = gate_pt(u + du, z + R.uniform(-.008, .008), -.03 - .0175 - .002)
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
            for v in bm.verts:
                v.co.x *= .012; v.co.z *= .012; v.co.y *= .005
                if v.co.y < 0: v.co.x *= .7; v.co.z *= .7                       # 釘頭外面一點點圓
            o = K.mesh_obj(bm, 'QY01_Nail', FE); o.location = c_; o.rotation_euler = (0, 0, ang + R.uniform(-.3, .3) * 0 + 0)
            o.rotation_euler.y = R.uniform(-.25, .25)
            nails.append(o); npts.append(c_)
Q.nail_stains(WGZ, npts); Q.nail_stains(WGX, npts)
latch = Q.rope_wrap('QY01_Latch', (GATE + .015, -D2 + T * .5, .60), (0, 0, 1), .072, 2.5, .03, RP, .006)

# ---------- 屋架：四根柱、前後兩道樑、六根椽 ----------
posts = []
for sx in (-1, 1):
    for y, h, s_ in ((YF, HF, .11), (YB, HB, .12)):                         # 立在牆頂石上，柱腳塞進石縫
        z0 = WH - .06
        posts.append(K.hewn_box('QY01_Post', (sx * PX, y, (z0 + h + .05) / 2), (s_, s_, h + .05 - z0), WZ, wob=1.4))
beams = [K.hewn_box('QY01_Beam', (0, YF, HF + .035), (2.66, .10, .09), WX, wob=1.3),
         K.hewn_box('QY01_Beam', (0, YB, HB + .035), (2.66, .11, .10), WX, wob=1.3)]
ra = math.atan(SLP)
rafters = []
ya, yb = YF - .2, YB + .1                                                  # 椽從前簷到後樑外一點，不穿出草把
Lr = (yb - ya) / math.cos(ra); ym = (ya + yb) / 2
for i in range(6):
    x = -1.15 + i * .46 + R.uniform(-.03, .03)
    rafters.append(K.hewn_box('QY01_Rafter', (x, ym, HF + .09 + (ym - YF) * SLP), (.07, Lr, .065), WY, rot=(ra, 0, 0), wob=1.6))
for k, yy in enumerate((YF - .12, YF + .16, YF + .44, YF + .7)):            # 椽上橫綁的細竹條（草片綁在上面）
    zz = HF + .09 + (yy - YF) * SLP + .045
    rafters.append(Q.tube('QY01_Batten', [(-W2 - .12, yy, zz), (0, yy + .004, zz - .006), (W2 + .12, yy, zz)], .017, WX, 8))
lash = []
for sx in (-1, 1):
    for y, h in ((YF, HF), (YB, HB)):
        lash.append(Q.rope_wrap('QY01_Lash', (sx * PX, y, h - .06), (0, 0, 1), .075, 3, .03, RP, .006))

# ---------- 茅草頂：四層草片，一層壓一層，每層下緣參差、往下垂 ----------
EY0, EY1, EX = YF - .36, YB + .24, W2 + .2
def roof_z(y): return HF + .2 + (y - YF) * SLP
th_parts = []
NCOUR = 4
span = EY1 - EY0
for ci in range(NCOUR):
    bm = bmesh.new(); vt = []
    y_lo = EY0 + span * ci / (NCOUR + .3)
    NX, NY = 44, 10
    sd = Vector((ci * 7.1, 3.3, 0))
    grid = []
    for j in range(NY + 1):
        t = j / NY; row = []
        for i in range(NX + 1):
            x = -EX + 2 * EX * i / NX
            edge = .045 * K.fb(Vector((x * 3, ci, 0)) + sd, 1, 3) + .02 * math.sin(x * 23 + ci)
            y = y_lo + edge * (1 - t) + (EY1 - y_lo) * t
            lift = ci * .045 + .04 * t ** .5
            droop = -.085 * (1 - t) ** 2.5                                           # 下緣往下垂
            z = roof_z(y) + lift + droop + .018 * K.fb(Vector((x * 2, y * 2, ci)), 1, 3)
            xe = x + (.03 * K.fb(Vector((y * 3, ci, 5)), 1, 2) if i in (0, NX) else 0)
            row.append(bm.verts.new((xe, y, z)))
        grid.append(row)
    for j in range(NY):
        for i in range(NX):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    o = K.mesh_obj(bm, f'QY01_ThatchCourse{ci}', TH)
    vg = o.vertex_groups.new(name='thk')                                    # 只有下緣那段厚（簷口草把的切口）；往上漸薄到剛好壓在竹條上，底下的椽子、竹條才看得到
    for j in range(NY + 1):
        t = j / NY; w = 1. if t <= .12 else max(.3 if ci == 0 else .6, 1 - (t - .12) / .2 * (.7 if ci == 0 else .4))
        vg.add([j * (NX + 1) + i for i in range(NX + 1)], w, 'REPLACE')
    sm = o.modifiers.new('t', 'SOLIDIFY'); sm.vertex_group = 'thk'; sm.thickness_vertex_group = 0.; sm.thickness = .17 if ci == 0 else .085                     # 簷口那層最厚（參考圖約 0.25 m）; sm.offset = -1
    Q.set_attr(o, 'tv', [R.uniform(.3, .7)] * len(o.data.vertices))
    th_parts.append(o)
# 後簷頂：一捆滾成圓的草把，壓住最上面，用三道繩綁
roll_pts = []
yr, zr = EY1 - .08, roof_z(EY1 - .08) + .12
bm = bmesh.new(); rings = []
NUu, NVv = 64, 12
for i in range(NUu + 1):
    x = -EX - .04 + (2 * EX + .08) * i / NUu
    ring = []
    for k in range(NVv):
        a = 2 * math.pi * k / NVv
        r = .085 * (1 + .12 * K.fb(Vector((x * 4, a, 1)), 1, 3))
        ring.append(bm.verts.new((x, yr + r * math.cos(a) * 1.15, zr + r * math.sin(a) * .8)))
    rings.append(ring)
for a_, b_ in zip(rings, rings[1:]):
    for k in range(NVv): bm.faces.new((a_[k], a_[(k + 1) % NVv], b_[(k + 1) % NVv], b_[k]))
bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
roll = K.mesh_obj(bm, 'QY01_ThatchRoll', THX); Q.set_attr(roll, 'tv', [.4] * len(roll.data.vertices))
ties = [Q.rope_wrap('QY01_RollTie', (x, yr, zr), (1, 0, 0), .1, 2, .025, RP, .006) for x in (-1.0, 0.05, 1.05)]
# 壓草：草把上一根脊竿、屋面中段一根壓草竿，竿下兩道橫繩把草片勒住（參考三視圖 tv-3）
def top_lift(y):
    return max(ci * .045 + .04 for ci in range(NCOUR) if EY0 + span * ci / (NCOUR + .3) - .02 <= y)
def pole(name, y, dz, r, sag=.012):
    pts = [(x, y + .01 * K.fb(Vector((x, y, 3)), 1, 2), roof_z(y) + dz - sag * math.sin(math.pi * (x + EX) / (2 * EX))) for x in [-EX - .06 + (2 * EX + .12) * i / 24 for i in range(25)]]
    return Q.tube(name, pts, r, WX, 10)
poles = [pole('QY01_RidgePole', yr, .12 + .07 + .035, .04, .0), pole('QY01_WeightPole', YF + .42, top_lift(YF + .42) + .03, .032)]
for yy in (YF + .12, YF + .70):
    pts = [(x, yy, roof_z(yy) + top_lift(yy) - .004 + .006 * K.fb(Vector((x * 6, yy, 1)), 1, 2) - .015 * math.sin(math.pi * (x + EX) / (2 * EX))) for x in [-EX + 2 * EX * i / 60 for i in range(61)]]
    poles.append(Q.tube('QY01_BindRope', pts, .007, RP, 6))

# 屋簷、兩側散出來的草莖；屋面上翹起的草
bm = bmesh.new(); vt = []
def add(p0, p1, r):
    Q.ribbon_strand(bm, p0, p1, r); vt.extend([R.random()] * 4)
for k in range(3600):
    s = R.random()
    if s < .62:
        x = R.uniform(-EX, EX); y = EY0 + R.uniform(-.02, .05) + .03 * K.fb(Vector((x * 3, 0, 0)), 1, 3)
        p0 = Vector((x, y, roof_z(y) - .03 + R.uniform(-.16, .03)))
        d = Vector((R.uniform(-.25, .25), -R.uniform(.25, .7), -1)).normalized()
        add(p0, p0 + d * R.uniform(.08, .28), R.uniform(.0018, .0034))
    else:
        sx = -1 if s < .81 else 1
        y = R.uniform(EY0, EY1); p0 = Vector((sx * (EX + R.uniform(-.03, .02)), y, roof_z(y) + R.uniform(-.02, .09)))
        d = Vector((sx * R.uniform(.2, .6), R.uniform(-.4, .2), -1)).normalized()
        add(p0, p0 + d * R.uniform(.06, .2), R.uniform(.0018, .003))
for ci in range(1, NCOUR):                                                   # 每一層草片的下緣：一排草把的末端（屋面一階一階的樣子）
    y_lo = EY0 + span * ci / (NCOUR + .3)
    for k in range(950):
        x = R.uniform(-EX, EX); y = y_lo + .045 * K.fb(Vector((x * 3, ci, 0)) + Vector((ci * 7.1, 3.3, 0)), 1, 3) + .02 * math.sin(x * 23 + ci) + R.uniform(-.01, .05)
        p0 = Vector((x, y, roof_z(y) + ci * .045 + R.uniform(-.03, .015)))
        d = Vector((R.uniform(-.2, .2), -1, -SLP - R.uniform(.02, .25))).normalized()        # 貼著屋面往下，不翹起來（翹起來的影子會把屋面畫成一條條黑線）
        add(p0, p0 + d * R.uniform(.05, .16), R.uniform(.0018, .003))
for k in range(1300):
    x = R.uniform(-EX, EX); y = R.uniform(EY0 + .05, EY1 - .15)
    p0 = Vector((x, y, roof_z(y) + top_lift(y) - .01 + .02 * K.fb(Vector((x * 2, y * 2, 0)), 1, 3)))
    add(p0, p0 + Vector((R.uniform(-.15, .15), -1, -SLP + R.uniform(-.03, .1))).normalized() * R.uniform(.08, .24), R.uniform(.0015, .0026))
straws_roof = K.mesh_obj(bm, 'QY01_RoofStraws', THS); Q.set_attr(straws_roof, 'tv', vt)

# ---------- 泥地：被踩爛（蹄印、拱過的坑），靠石槽和門口最爛、最濕 ----------
FX0, FX1, FY0, FY1 = -W2 + T - .02, W2 - T + .02, -D2 + T - .02, D2 - T + .02
TRX, TRY0, TRY1, TRW, TRH = W2 - T - .21, -D2 + T + .04, -D2 + T + 1.02, .36, .30      # 石槽（沿右牆，前段露天）
dents = [(R.uniform(FX0, FX1), R.uniform(FY0, FY1), R.uniform(.018, .034), R.uniform(.012, .028)) for _ in range(300)]
pits = [(-.15, -.30, .22, .045), (.35, .15, .18, .03), (-.38, .05, .15, .03)]                 # 拱出來的淺坑
def floor_h(x, y):
    h = .03 + .03 * K.fb(Vector((x * 2.2, y * 2.2, 0)), 1, 4) + .009 * K.fb(Vector((x * 9, y * 9, 1)), 1, 3) + .006 * K.fb(Vector((x * 30, y * 30, 2)), 1, 2)
    dw = min(x - FX0, FX1 - x, y - FY0, FY1 - y)
    h += .035 * max(0, 1 - dw / .14)                                                         # 牆根泥土堆高
    for cx, cy, r, d in dents:
        q = ((x - cx) / r) ** 2 + ((y - cy) / (r * .8)) ** 2
        if q < 1.6: h -= d * max(0, 1 - q) + .004 * max(0, 1 - abs(q - 1.15) / .3)
    for cx, cy, r, d in pits:
        q = ((x - cx) ** 2 + (y - cy) ** 2) / r ** 2
        if q < 1.3: h -= d * max(0, 1 - q) ** 1.5
    if TRX - TRW / 2 - .3 < x < TRX - TRW / 2 and TRY0 < y < TRY1: h -= .012 * (1 - (TRX - TRW / 2 - x) / .3)   # 槽邊被踩低
    return max(h, .008)
bm = bmesh.new(); res = .022
nx, ny = int((FX1 - FX0) / res), int((FY1 - FY0) / res)
G = [[bm.verts.new((FX0 + (FX1 - FX0) * i / nx, FY0 + (FY1 - FY0) * j / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
wet = []
hs = []
for row in G:
    for v in row:
        v.co.z = floor_h(v.co.x, v.co.y); hs.append(v.co.z)
hmin, hmax = min(hs), max(hs)
for row in G:
    for v in row:
        x, y = v.co.x, v.co.y
        w = 1 - (v.co.z - hmin) / (hmax - hmin)
        w = w ** 1.6 + .35 * max(0, 1 - math.hypot(x - (TRX - .3), y - (TRY0 + .3)) / .55) + .25 * max(0, 1 - math.hypot(x, y - FY0) / .45)
        wet.append(min(1, w))
for j in range(ny):
    for i in range(nx):
        bm.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
floor = K.mesh_obj(bm, 'QY01_Floor', MUD); Q.set_attr(floor, 'wet', wet)

# 門口外：豬進出、人倒餿水踩出來的一片爛泥。放射狀網格（邊是順的曲線，不是格子鋸齒），整片在地面上，邊緣薄到 1.5 mm
bm = bmesh.new(); AX, AYD = .62, .48
NR, NA = 20, 56
adents = [(R.uniform(-.42, .42), R.uniform(-D2 - .38, -D2), R.uniform(.02, .034), R.uniform(.008, .016)) for _ in range(90)]
def mud_z(x, y, fade):
    h = .006 + .006 * K.fb(Vector((x * 6, y * 6, 3)), 1, 3) + .003 * K.fb(Vector((x * 25, y * 25, 4)), 1, 2)
    for cx, cy, r, d in adents:
        qq = ((x - cx) / r) ** 2 + ((y - cy) / (r * .8)) ** 2
        if qq < 1.6: h -= d * max(0, 1 - qq) - .003 * max(0, 1 - abs(qq - 1.15) / .3)
    return .0015 + max(0., h + .004) * fade
rings_ = []
for ri in range(1, NR + 1):
    t = ri / NR; ring = []
    for ai in range(NA + 1):
        th = math.pi + math.pi * ai / NA
        edge = 1 + .16 * K.fb(Vector((math.cos(th) * 2, math.sin(th) * 2, 9)), 1, 3)     # 外緣不規則
        x = AX * t * edge * math.cos(th); y = -D2 + .03 + (AYD + .03) * t * edge * math.sin(th)
        ring.append(bm.verts.new((x, y, mud_z(x, y, (1 - t) ** .7))))
    rings_.append(ring)
c0 = bm.verts.new((0, -D2 + .03, mud_z(0, -D2 + .03, 1.)))
for ai in range(NA): bm.faces.new((c0, rings_[0][ai], rings_[0][ai + 1]))
for p_, q_ in zip(rings_, rings_[1:]):
    for ai in range(NA): bm.faces.new((p_[ai], q_[ai], q_[ai + 1], p_[ai + 1]))
bm.verts.index_update()
awet = [0.] * len(bm.verts)
for v in bm.verts: awet[v.index] = max(0., (.008 - v.co.z) / .008) * (1 if v.co.z > .0025 else .2)   # 只有腳印坑裡積水；外圈是乾的
apron = K.mesh_obj(bm, 'QY01_GateMud', MUD); Q.set_attr(apron, 'wet', awet)

# 後半屋頂下的乾草窩：一片隆起的草墊＋上面亂堆的草莖；前半散落的稻草被踩進泥裡
bm = bmesh.new(); vt = []
BX0, BX1, BY0, BY1 = FX0 + .02, FX1 - .02, .02, FY1 - .01
def bed_h(x, y):
    t = min(1, max(0, (y - BY0) / .28)) * min(1, max(0, (BX1 - x) / .25)) * min(1, max(0, (x - BX0) / .2))
    return floor_h(x, y) + t * (.07 + .04 * K.fb(Vector((x * 3, y * 3, 2)), 1, 3)) + .015 * max(0, (y - .3) / .4)
nb, mb = 40, 14
Gb = [[bm.verts.new((BX0 + (BX1 - BX0) * i / nb, BY0 + (BY1 - BY0) * j / mb, 0)) for i in range(nb + 1)] for j in range(mb + 1)]
for row in Gb:
    for v in row: v.co.z = bed_h(v.co.x, v.co.y) - .004
for j in range(mb):
    for i in range(nb): bm.faces.new((Gb[j][i], Gb[j][i + 1], Gb[j + 1][i + 1], Gb[j + 1][i]))
bed = K.mesh_obj(bm, 'QY01_StrawBed', THX); Q.set_attr(bed, 'tv', [R.uniform(.5, .8) for _ in bed.data.vertices])
bm = bmesh.new()
for k in range(2600):
    if k < 1900:
        x, y = R.uniform(BX0, BX1), R.uniform(BY0 - .06, BY1)
        z = bed_h(x, y) + R.uniform(-.005, .03)
    else:
        x, y = R.uniform(FX0 + .05, FX1 - .05), R.uniform(FY0 + .03, BY0)
        if TRX - TRW / 2 - .02 < x < TRX + TRW / 2 + .02 and y < TRY1: continue
        z = floor_h(x, y) + R.uniform(-.004, .006)
    a = R.uniform(0, math.tau); L_ = R.uniform(.08, .26)
    d = Vector((math.cos(a), math.sin(a), R.uniform(-.15, .35) if k < 1900 else R.uniform(-.08, .08)))
    p0 = Vector((x, y, z))
    Q.prism_strand(bm, p0, p0 + d.normalized() * L_, R.uniform(.0018, .0028), .0018); vt.extend([R.random()] * 6)
loose = K.mesh_obj(bm, 'QY01_LooseStraw', STR); Q.set_attr(loose, 'tv', vt)

# ---------- 長石槽：整塊石頭鑿的，槽口磨光；裡面剩一點餿水 ----------
trough = K.cut_stone('QY01_Trough', (TRW, TRY1 - TRY0, TRH), TR, seed=7, chip=1.1)
trough.location = (TRX, (TRY0 + TRY1) / 2, TRH / 2 - .02)
bpy.context.view_layer.update()
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
bmesh.ops.scale(bm, vec=(TRW - .12, TRY1 - TRY0 - .13, .32), verts=bm.verts)
cut = K.mesh_obj(bm, 'CUT', MO, False); cut.location = (TRX, (TRY0 + TRY1) / 2, TRH - .02 + .16 - .17)
bv = cut.modifiers.new('b', 'BEVEL'); bv.width = .05; bv.segments = 5
Q.apply_mods([cut])
bo = trough.modifiers.new('cut', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
Q.apply_mods([trough]); bpy.data.objects.remove(cut)
Q.sel([trough]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
wr = []
for v in trough.data.vertices:
    x, y, z = v.co
    top = max(0, 1 - (TRH - .02 - z) / .045)
    wr.append(top)
Q.set_attr(trough, 'tv', [.55] * len(trough.data.vertices)); Q.set_attr(trough, 'wr', wr)
# 槽口被豬嘴和手磨光：讀 wr，顏色淺一點、粗糙度低
N_, L_ = TR.node_tree.nodes, TR.node_tree.links
B_ = next(n for n in N_ if n.type == 'BSDF_PRINCIPLED')
at = N_.new('ShaderNodeAttribute'); at.attribute_name = 'wr'
src = B_.inputs['Base Color'].links[0].from_socket
pol = K.mth(N_, L_, 'MULTIPLY', at.outputs['Fac'], K.mask(N_, L_, K.nz(N_, L_, 6, 4, .6), .3, .55))
L_.new(K.mix(N_, L_, K.mth(N_, L_, 'MULTIPLY', pol, .55), src, (.36, .32, .26)), B_.inputs['Base Color'])
L_.new(K.mth(N_, L_, 'SUBTRACT', .86, K.mth(N_, L_, 'MULTIPLY', pol, .5)), B_.inputs['Roughness'])
# 槽裡：餿水面＋槽壁上一圈髒
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=8, y_segments=20, size=.5)
for v in bm.verts:
    v.co.x *= (TRW - .13) / 1.0; v.co.y *= (TRY1 - TRY0 - .14) / 1.0; v.co.z = .003 * K.fb(v.co * 8, 1, 2)
sw = K.mesh_obj(bm, 'QY01_TroughSwill', SW); sw.location = (TRX, (TRY0 + TRY1) / 2, TRH - .14)

# ---------- 牆外的木餿水桶（正面柵門左邊），桶口沾著往下流的髒 ----------
BXc, BYc = .82, -D2 - .27
staves = []
NS = 15
RB = random.Random(303)                                                       # 桶板自己的亂數，不動到後面其他東西
for i in range(NS):
    a = 2 * math.pi * i / NS + R.uniform(-.01, .01)
    prof = [(.172, 0), (.182, .08), (.193, .2), (.20, .33), (.203, .40)]
    bm = bmesh.new(); rings = []
    wdt = 2 * math.pi / NS * .985
    th, pr = RB.uniform(.014, .019), RB.uniform(-.003, .003)                     # 每片厚薄、外凸不一樣；桶口高低不齊、頂端斜一點（手工削的）
    top, tilt = RB.uniform(-.008, .013), RB.uniform(-.006, .006)
    for r, z in prof:
        ring = []
        for e, (dr, da) in enumerate(((0, -wdt / 2), (0, wdt / 2), (-th, wdt / 2), (-th, -wdt / 2))):
            rr_ = r + pr + dr + .002 * K.fb(Vector((i, z * 8, e)), 1, 2)
            ring.append(bm.verts.new((rr_ * math.cos(a + da), rr_ * math.sin(a + da), z + ((top + tilt * (1 if e in (1, 2) else -1)) if z > .39 else 0))))
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        for e in range(4): bm.faces.new((p[e], p[(e + 1) % 4], q[(e + 1) % 4], q[e]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.0022, segments=1, affect='EDGES', clamp_overlap=True)   # 稜邊磨圓一點，邊上才有一條受光的磨痕
    o = K.mesh_obj(bm, 'QY01_Stave', BKT, False)
    o.rotation_euler.z = 0                                                     # 木紋沿 Z
    Q.set_attr(o, 'tv', [R.random()] * len(o.data.vertices))
    staves.append(o)
bot = Q.lathe('QY01_BucketBottom', [(0, .025), (.17, .025), (.17, .045), (0, .045)], BKT, 30)
hoops = []
for z, r in ((.07, .181), (.31, .2)):
    hoops.append(Q.lathe('QY01_Hoop', [(r + .002, z - .016), (r + .009, z - .014), (r + .009, z + .014), (r + .002, z + .016)], FE, 40))
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=30, radius=.185)
for v in bm.verts: v.co.z = .002 * K.fb(v.co * 10, 1, 2)
bsw = K.mesh_obj(bm, 'QY01_BucketSwill', SW); bsw.location = (0, 0, .30)
ladle = [Q.tube('QY01_LadleHandle', [(.02, -.05, .26), (.1, -.13, .5), (.17, -.2, .72)], .014, BKT, 8),
         Q.lathe('QY01_LadleCup', [(0, -.06), (.06, -.055), (.075, -.02), (.078, .0), (.072, .0), (.068, -.017), (.055, -.048), (0, -.052)], BKT, 18)]
ladle[1].location = (.02, -.05, .31)
bucket = staves + [bot] + hoops + [bsw] + ladle
for o in bucket:
    o.location = Vector(o.location) + Vector((BXc, BYc, 0))
    o.rotation_euler.z += 0
# 桶外流下的髒：桶的木材質加一條從桶口往下的污痕
N_, L_ = BKT.node_tree.nodes, BKT.node_tree.links
B_ = next(n for n in N_ if n.type == 'BSDF_PRINCIPLED')
src = B_.inputs['Base Color'].links[0].from_socket
drip = K.mth(N_, L_, 'MULTIPLY', K.mask(N_, L_, K.nz(N_, L_, 1, 4, .6, (16, 16, .7)), .5, .62), K.mask(N_, L_, Q.world_z(N_, L_), .12, .38))
L_.new(K.mix(N_, L_, K.mth(N_, L_, 'MULTIPLY', drip, .8), src, (.04, .035, .016)), B_.inputs['Base Color'])
Q.stave_weather(BKT, (BXc, BYc))                                              # 纖維起毛、水漬、桶口摸淺、桶腳濺泥、粗糙度拉高（不像塑膠）
Q.bucket_marks(BKT, (BXc, BYc), (.07, .31), .30)                               # 桶裡水線、箍下鏽痕

PARTS = [walls] + cores + gp + gate + [latch] + nails + posts + beams + rafters + lash + th_parts + [roll] + ties + poles + [straws_roof, floor, apron, bed, loose, trough, sw] + bucket
for o in PARTS:
    if o.name.startswith('QY01_') is False: o.name = 'QY01_' + o.name

dg = bpy.context.evaluated_depsgraph_get()
TRI = sum(len(o.evaluated_get(dg).to_mesh().loop_triangles) for o in PARTS)
lo, hi = Q.bounds(PARTS)
print('QY01 TRIS', TRI, 'SIZE', [round(v, 3) for v in hi - lo], 'MIN', [round(v, 3) for v in lo], flush=True)

look = arg('look')
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1')
    if 'clay' in AV: Q.clay()
    Q.stage(wall='nowall' not in AV, samples=int(arg('samples', 96)))
    shots = [('front34', (-3.4, -4.3, 2.1), (0, -.1, .7), 35), ('player', (2.6, -3.3, 1.65), (0, 0, .6), 32),
             ('back', (2.9, 3.0, 2.6), (0, .2, .9), 35), ('top', (.3, -1.3, 5.6), (0, 0, .3), 30),
             ('close_trough', (-.15, -1.15, 1.75), (.7, -.2, .15), 40), ('inside', (-.1, -2.5, 3.3), (0, -.15, 0), 30), ('close_wall', (-1.9, -1.75, .95), (-1.0, -1.0, .5), 45), ('close_gate', (-.25, -2.05, .75), (-.05, -1.0, .45), 40), ('close_bucket', (.62, -2.1, .72), (.82, -1.27, .22), 40), ('back_low', (1.8, 3.9, 1.6), (0, .3, 1.5), 35), ('close_thatch', (-1.85, -1.55, 1.75), (-.6, .2, 1.55), 40)]
    only = arg('shots')
    for nm, loc, tg, ln in shots:
        if only and nm not in only.split(','): continue
        wl = bpy.data.objects.get('REF_Wall')
        if wl: wl.hide_render = nm in ('back', 'top', 'back_low')
        Q.shoot(os.path.join(look, f'{SID}_{nm}_{tag}.png'), loc, tg, ln)
    if 'save' in AV:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(look, f'{SID}_{tag}.blend'), compress=True)

if 'build' in AV:
    ground = cores + [trough, sw, floor, apron]
    stone = [walls] + ground
    straw = th_parts + [roll, bed]
    small = gp + gate + [latch] + nails + bucket                                  # 近看最多的門和木桶自己一張圖
    woody = [o for o in PARTS if o not in stone + straw + small + [straws_roof, loose]]
    info = dict(
        name_zh='青溪村豬圈 QY01a（石牆＋茅草斜頂）',
        work_pack='docs/execution/2026-12-15/B-150h-josh.md（規格：docs/execution/2026-12-07/B-150h-yard-life.md QY01）',
        placement='Z2 後院 H11（擺放由核心組做）',
        note='平面 2.5 × 2 m、亂石矮牆高 0.9 m（暖灰褐花崗岩，照 QS01 那套）、牆厚 0.34 m；正面（-Y）中間一扇往裡半開的舊木板柵門（0.74 m 洞），麻繩當鉸鏈。'
             '後面六成搭一片單坡茅草頂：前柱立在兩側牆頂、頂高 1.36 m，後柱立在後牆頂、頂高 1.92 m（約 33°）；四層草片一層壓一層，每層下緣一排草把末端，'
             '屋面一根壓草竿、兩道橫繩，後簷一捆草把加脊竿。裡面是被踩爛的泥地（蹄印、拱過的淺坑、靠石槽和門口最濕），後半屋頂下鋪一層乾草，前半散落稻草；'
             '右牆邊一條整塊鑿的長石槽（1.0 × 0.36 × 0.3 m，槽口磨亮，裡面剩一點餿水）；牆外柵門右邊一個舊木餿水桶（鐵箍、木瓢）。沒有動物。',
        reference='art/references/QY01a/（Codex image_gen 出的情境圖 4 張、三視圖 4 張；選用與理由見 prompt.txt）',
        method='程序建模（art/source/qingxi-yards-b/qy01.py＋qy_common.py），材質照 docs/standards/material-kit 的 ct_mats 做法（花崗岩、舊木、茅草、苔），烘成五套 2048 貼圖（牆石、地面與石槽、茅草、屋架木頭、柵門與木桶）；屋簷和地上的細草莖不另外烘，UV 指到根部那塊茅草',
        double_sided='茅草、稻草的材質要雙面（Unity：Render Face = Both）',
        texel_density_px_per_m_median={'Wall': 366, 'Ground': 357, 'GateBucket': 702, 'Wood': 467, 'Thatch': 312},
        texel_density_note='LOD0 各材質面的中位數（2048 貼圖）；細草莖不算（UV 指到根部的草片，不佔貼圖面積）。數字是 2026-12-16 這版實測，改模型後要重量',
    )
    cols = [((-W2, -D2, 0), (-GATE, -D2 + T, WH)), ((GATE, -D2, 0), (W2, -D2 + T, WH)), ((-W2, D2 - T, 0), (W2, D2, WH)),
            ((-W2, -D2, 0), (-W2 + T, D2, WH)), ((W2 - T, -D2, 0), (W2, D2, WH)), ((-GATE, -D2 + .1, 0), (GATE, -D2 + .3, .86)),
            ((BXc - .21, BYc - .21, 0), (BXc + .21, BYc + .21, .42))]
    socks = [('Socket_Gate', (0, -D2, 0)), ('Socket_TroughFill', (W2 + .05, (TRY0 + TRY1) / 2, WH)), ('Socket_SwillBucket', (BXc, BYc, 0))]
    d, L, cl = Q.run_build(SID, VER, [('Wall', [walls]), ('Ground', ground), ('Thatch', straw), ('Wood', woody), ('GateBucket', small)], int(arg('tex', 2048)), info, cols, socks, ratios=((1, .5), (2, .2)),
                           strands=[(straws_roof, 'Thatch', 4), (loose, 'Thatch')])
    Q.validate(d, SID, VER, {'size': (3.11, 2.60, 2.52), 'materials': 5, 'ctol': .3})
