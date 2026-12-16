# ST04 村東竹屋 v001（故事：柳知微住在村東的竹屋，是太玄道院來的，說話很輕）
#   照 three-view.png：磚砌花崗石基＋三級石階；牆＝直立整根竹＋橫竹＋深色繩綁；前廊兩根粗竹柱＋竹欄杆；
#   兩扇圓窗、中間一對木格門、門楣木匾；黑瓦雙坡頂、簷角微翹、竹椽圓頭；簷角竹風鈴、矮竹凳、陶缸
#   blender -b --factory-startup -P st04_house.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST04_bamboo_house/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1204); sc = bpy.context.scene

# ---------- 尺寸 ----------
ZB = .50                          # 石基頂
X0, YF, YB, YV = 2.6, -1.0, 2.1, -2.0     # 屋身半寬、前牆、後牆、前廊柱線（正面在 −Y）
RY, ANG = .05, 31.0               # 屋脊 y、屋面角度
TN = math.tan(math.radians(ANG))
EVZ = 3.45                        # r3：前廊樑高（r2 3.05 房子太扁）
ZR = EVZ + (RY - YV) * TN         # 屋脊高
EV = 2.75                         # 屋簷離屋脊的水平距離


def zr(y):                        # 椽子頂面高度
    return ZR - abs(y - RY) * TN


# ---------- 材質 ----------
def bamboo_mat(name, axis):
    """乾竹：每根一個顏色（枯黃／黃綠／灰綠），竹節深一圈，順著竹子的細纖維，近地面髒一點"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    cid = N.new('ShaderNodeAttribute'); cid.attribute_name = 'cid'; nd = N.new('ShaderNodeAttribute'); nd.attribute_name = 'nd'
    c = K.ramp(N, L, cid.outputs['Fac'], [(0, (.38, .24, .07)), (.45, (.52, .36, .12)), (.75, (.46, .34, .12)), (1, (.30, .27, .10))])
    st = {'X': (.04, 1, 1), 'Y': (1, .04, 1), 'Z': (1, 1, .04)}[axis]
    fib = K.nz(N, L, 45, 4, .6, stretch=st)
    c = K.mix(N, L, .55, c, K.ramp(N, L, fib, [(.3, (.70, .70, .70)), (.7, (1.25, 1.22, 1.15))]), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 6, 5, .6), .5, .7), .35), c, (.14, .14, .11))         # 灰白風化斑
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', nd.outputs['Fac'], .8), c, (.10, .07, .035))                                # 竹節
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.obj_z(N, L), 1.0, .55), .5), c, (.07, .06, .04))          # 近地面髒
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .5
    L.new(K.bump(N, L, K.mth(N, L, 'ADD', fib, K.mth(N, L, 'MULTIPLY', nd.outputs['Fac'], 2)), .3, .002), B.inputs['Normal'])
    return m


BV, BH, BY_ = bamboo_mat('ST4_BambooV', 'Z'), bamboo_mat('ST4_BambooX', 'X'), bamboo_mat('ST4_BambooY', 'Y')
CORD = bpy.data.materials.new('ST4_Cord'); N, L, B = K.nodes(CORD)
L.new(K.ramp(N, L, K.nz(N, L, 80, 3, .6), [(.3, (.025, .02, .015)), (.7, (.07, .055, .04))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
ST = K.stone('ST4_Stone', ((.11, .10, .088), (.33, .31, .27)), .10, .75, .5, 90)
TL = K.tile_mat('ST4_Tile', .55)
WDZ, WDX = K.old_wood('ST4_WoodZ', 'Z'), K.old_wood('ST4_WoodX', 'X')
PAPER = bpy.data.materials.new('ST4_Paper'); N, L, B = K.nodes(PAPER)
L.new(K.ramp(N, L, K.nz(N, L, 20, 6, .6), [(.3, (.62, .60, .53)), (.7, (.78, .76, .68))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
try: B.inputs['Subsurface Weight'].default_value = .2
except KeyError: pass
DARK = bpy.data.materials.new('ST4_Inside'); N, L, B = K.nodes(DARK); B.inputs['Base Color'].default_value = (.02, .016, .012, 1); B.inputs['Roughness'].default_value = .9


# ---------- 竹子幾何 ----------
class Buf:
    def __init__(s): s.b = bmesh.new(); s.cid = s.b.verts.layers.float.new('cid'); s.nd = s.b.verts.layers.float.new('nd')


def culm(buf, p0, p1, r, seg=8, nodes=.34, cid=None, cap=True):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; Ln = d.length
    if Ln < .02: return
    d.normalize(); u = d.orthogonal().normalized(); v = d.cross(u)
    cv = R.random() if cid is None else cid; ph = R.uniform(0, nodes)
    ts = {0.0, Ln}; k = ph
    while k < Ln:
        for o in (-.014, 0, .014):
            if 0 < k + o < Ln: ts.add(k + o)
        k += nodes * R.uniform(.9, 1.1)
    t = 0
    while t < Ln: ts.add(t); t += .12
    ts = sorted(ts); rings = []; wob = R.uniform(-1, 1)
    for t in ts:
        dn = min([abs(t - (ph + i * nodes)) for i in range(int(Ln / nodes) + 2)] or [1]); ndv = max(0, 1 - dn / .016)
        rr = r * (1 + .07 * ndv); c = p0 + d * t + u * .004 * wob * math.sin(t / max(Ln, .1) * math.pi)
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; vv = buf.b.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * rr); vv[buf.cid] = cv; vv[buf.nd] = ndv; ring.append(vv)
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(seg): buf.b.faces.new((r0[i], r0[(i + 1) % seg], r1[(i + 1) % seg], r1[i]))
    if cap:
        buf.b.faces.new(rings[0][::-1]); buf.b.faces.new(rings[-1])


def tie(buf, c, d, r):
    """繩綁：繞在橫竹上兩圈"""
    d = Vector(d).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    for off in (-.009, .009):
        rings = []
        for i in range(10):
            a = 2 * math.pi * i / 10; ce = Vector(c) + d * off + (u * math.cos(a) + v * math.sin(a)) * (r + .004)
            n = (u * math.cos(a) + v * math.sin(a)); ring = []
            for j in range(4):
                b_ = 2 * math.pi * j / 4; vv = buf.b.verts.new(ce + (n * math.cos(b_) + d * math.sin(b_)) * .0045); vv[buf.cid] = 0; vv[buf.nd] = 0; ring.append(vv)
            rings.append(ring)
        for i in range(10):
            for j in range(4): buf.b.faces.new((rings[i][j], rings[i][(j + 1) % 4], rings[(i + 1) % 10][(j + 1) % 4], rings[(i + 1) % 10][j]))


bv, bx, by, cd = Buf(), Buf(), Buf(), Buf()
RC, SP = .036, .074               # 牆竹半徑、間距

# ---------- 1. 石基、台階、前廊鋪石 ----------
PX0, PY0, PY1 = 3.0, -2.30, 2.40
k = 0
for side in range(4):
    for course in range(2):
        z0 = course * .25
        if side in (0, 2): a0, a1 = -PX0, PX0
        else: a0, a1 = PY0 + .3, PY1 - .3
        t = a0 + (.3 if course else 0) * R.random()
        while t < a1 - .05:
            ln = min(R.uniform(.5, .8), a1 - t)
            if side == 0: c, s = (t + ln / 2, PY0 + .15, z0 + .125), (ln - .01, .3, .245)
            elif side == 2: c, s = (t + ln / 2, PY1 - .15, z0 + .125), (ln - .01, .3, .245)
            elif side == 1: c, s = (PX0 - .15, t + ln / 2, z0 + .125), (.3, ln - .01, .245)
            else: c, s = (-PX0 + .15, t + ln / 2, z0 + .125), (.3, ln - .01, .245)
            o = K.cut_stone('ST04_Base', s, ST, k, .8, .025); o.location = c; k += 1; t += ln
o = K.cut_stone('ST04_BaseFill', (2 * PX0 - .5, PY1 - PY0 - .5, .46), ST, 99, .2, .05); o.location = (0, (PY0 + PY1) / 2, .23)
for ix in range(12):                                                                       # 前廊鋪石
    for iy in range(3):
        y0 = PY0 + iy * .44
        o = K.cut_stone('ST04_Pave', (.49, .43, .06), ST, 200 + ix * 3 + iy, .5, .025); o.location = (-PX0 + .25 + ix * .5, y0 + .22, ZB - .025)
for kk in range(3):                                                                         # 三級石階
    yy = PY0 - (3 - kk) * .3; h = (kk + 1) * ZB / 3
    o = K.cut_stone('ST04_Step', (2.0, PY0 - yy, h), ST, 300 + kk, .6, .025); o.location = (0, (yy + PY0) / 2, h / 2)

# ---------- 2. 竹牆 ----------
DOOR = .64; WIN = [(-1.62, 1.75), (1.62, 1.75)]; WR = .52


def wall_x(y, top_fn, openings=True, face=-1):
    """沿 x 排的牆（前牆／後牆）"""
    x = -X0 + RC
    while x < X0 - RC + .001:
        top = top_fn(x); segs = [(ZB, top)]
        if openings:
            if abs(x) < DOOR: segs = [(2.64, top)]
            for cx, cz in WIN:
                if abs(x - cx) < WR + .02:
                    dz = math.sqrt(max(0, (WR + .02) ** 2 - (x - cx) ** 2)); segs = [(ZB, cz - dz), (cz + dz, top)]
        for z0, z1 in segs: culm(bv, (x, y, z0), (x, y, z1), RC * R.uniform(.92, 1.08))
        x += SP


def wall_y(x, y0, y1):
    y = y0 + RC
    while y < y1 - RC + .001:
        culm(bv, (x, y, ZB), (x, y, zr(y) - .05), RC * R.uniform(.92, 1.08)); y += SP


wall_x(YF, lambda x: zr(YF) - .05, True)
wall_x(YB, lambda x: zr(YB) - .05, False)
wall_y(-X0, YF, YB); wall_y(X0, YF, YB)

# 橫竹＋繩綁（牆外側）
RAILZ = (ZB + .10, 1.18, 2.30, 2.96, EVZ - .09)
for z in RAILZ:
    for y, sgn in ((YF, -1), (YB, 1)):
        segs = [(-X0, X0)]
        if y == YF and z < 2.64: segs = [(-X0, -DOOR - .05), (DOOR + .05, X0)]
        for a, b_ in segs:
            yy = y + sgn * (RC + .03); culm(bx, (a - .04, yy, z), (b_ + .04, yy, z), .03)
            x = a + SP * 2
            while x < b_ - .05: tie(cd, (x, yy, z), (1, 0, 0), .03); x += SP * 4
    for x, sgn in ((-X0, -1), (X0, 1)):
        xx = x + sgn * (RC + .03); culm(by, (xx, YF - .04, z), (xx, YB + .04, z), .03)
        y = YF + SP * 2
        while y < YB - .05: tie(cd, (xx, y, z), (0, 1, 0), .03); y += SP * 4
for x, y in ((-X0, YF), (X0, YF), (-X0, YB), (X0, YB)):                                   # 屋角粗竹柱
    culm(bv, (x, y, ZB - .02), (x, y, zr(y) + .02), .065, 10)

# ---------- 3. 前廊：兩根粗竹柱、橫樑、欄杆 ----------
for sx in (-1, 1):
    culm(bv, (sx * X0, YV, ZB - .02), (sx * X0, YV, zr(YV) + .02), .075, 10)
    culm(by, (sx * X0, YV - .05, EVZ - .09), (sx * X0, YF + .05, EVZ - .09), .045)                    # 柱到牆的穿枋
for z, rr in ((ZB + .85, .03), (ZB + .45, .022), (ZB + .08, .022)):
    for a, b_ in ((-X0, -1.02), (1.02, X0)):
        culm(bx, (a, YV, z), (b_, YV, z), rr)
    for sx in (-1, 1): culm(by, (sx * X0, YV, z), (sx * X0, YF, z), rr)
for a, b_ in ((-X0, -1.02), (1.02, X0)):
    x = a + .26
    while x < b_ - .05: culm(bv, (x, YV, ZB + .04), (x, YV, ZB + .88), .02); x += .26
    culm(bv, (b_, YV, ZB - .01), (b_, YV, ZB + .92), .035, 10)
for sx in (-1, 1):
    y = YV + .26
    while y < YF - .05: culm(bv, (sx * X0, y, ZB + .04), (sx * X0, y, ZB + .88), .02); y += .26

# ---------- 4. 門、圓窗、匾 ----------
for sx in (-1, 1): culm(bv, (sx * DOOR, YF - .02, ZB), (sx * DOOR, YF - .02, 2.66), .042)
culm(bx, (-DOOR - .08, YF - .03, 2.64), (DOOR + .08, YF - .03, 2.64), .042)
for sx in (-1, 1):                                                                          # 兩扇格門
    x0, x1 = (0, DOOR - .04) if sx > 0 else (-(DOOR - .04), 0); xc = (x0 + x1) / 2; w = x1 - x0
    for xx in (x0 + .025, x1 - .025): K.hewn_box('ST04_DoorStile', (xx, YF - .01, (ZB + 2.6) / 2), (.045, .04, 2.6 - ZB), WDZ, wob=.3)
    for zz in (ZB + .03, 1.0, 2.57): K.hewn_box('ST04_DoorRail', (xc, YF - .01, zz), (w, .04, .05), WDX, wob=.3)
    n = 5
    for i in range(1, n): K.hewn_box('ST04_DoorBarV', (x0 + w * i / n, YF - .005, 1.8), (.016, .02, 1.55), WDZ, wob=.2)
    for i in range(1, 16): K.hewn_box('ST04_DoorBarH', (xc, YF - .005, 1.0 + 1.57 * i / 16), (w, .02, .016), WDX, wob=.2)
    for zz in (.65, .82): K.hewn_box('ST04_DoorPanel', (xc, YF - .008, zz), (w - .04, .025, .06), WDX, wob=.2)
b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=.5); bmesh.ops.rotate(b, verts=b.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
bmesh.ops.scale(b, vec=(2 * DOOR, 1, 2.15), verts=b.verts); o = K.mesh_obj(b, 'ST04_DoorInside', DARK); o.location = (0, YF + .03, (ZB + 2.64) / 2)
for cx, cz in WIN:
    b = bmesh.new(); bmesh.ops.create_circle(b, cap_ends=True, segments=48, radius=WR + .02); bmesh.ops.rotate(b, verts=b.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    o = K.mesh_obj(b, 'ST04_WinPaper', PAPER); o.location = (cx, YF + .015, cz)
    b = Buf(); ring = []                                                                     # 圓窗框：一圈彎竹
    NR = 40; rings = []
    for i in range(NR):
        a = 2 * math.pi * i / NR; ce = Vector((cx + math.cos(a) * WR, YF - .01, cz + math.sin(a) * WR)); n = Vector((math.cos(a), 0, math.sin(a))); rg = []
        for j in range(8):
            bb = 2 * math.pi * j / 8; vv = b.b.verts.new(ce + (n * math.cos(bb) + Vector((0, 1, 0)) * math.sin(bb)) * .038); vv[b.cid] = .35; vv[b.nd] = 1 if i % 10 == 0 else 0; rg.append(vv)
        rings.append(rg)
    for i in range(NR):
        for j in range(8): b.b.faces.new((rings[i][j], rings[i][(j + 1) % 8], rings[(i + 1) % NR][(j + 1) % 8], rings[(i + 1) % NR][j]))
    K.mesh_obj(b.b, 'ST04_WinRing', BV)
    g = .115                                                                                 # 窗格
    for i in range(-4, 5):
        h = math.sqrt(max(0, WR ** 2 - (i * g) ** 2))
        if h > .05:
            K.hewn_box('ST04_WinBarV', (cx + i * g, YF - .005, cz), (.018, .022, 2 * h), WDZ, wob=.1)
            K.hewn_box('ST04_WinBarH', (cx, YF - .005, cz + i * g), (2 * h, .022, .018), WDX, wob=.1)
K.hewn_box('ST04_Plaque', (0, YF - .09, 2.98), (1.0, .045, .30), WDX, wob=.2)
K.hewn_box('ST04_PlaqueRim', (0, YF - .115, 2.98), (1.06, .012, .34), WDX, wob=.1)

# ---------- 5. 屋頂：檁、椽、望板、瓦、脊、博風 ----------
for y in (YV, YF, RY, (RY + YB) / 2, YB):                                                  # 檁（竹，兩端圓頭露在山牆外）
    culm(bx, (-3.35, y, zr(y) - .145), (3.35, y, zr(y) - .145), .06 if y in (YV, YB, RY) else .045, 10)
x = -3.4
while x < 3.41:                                                                             # 椽：竹，頭露在簷下
    for sgn in (-1, 1):
        culm(by, (x, RY, ZR - .07), (x, RY + sgn * EV, zr(RY + sgn * EV) - .05), .028)
    x += .30
for sgn in (-1, 1):                                                                         # 望板（暗）
    b = bmesh.new(); v = [b.verts.new(p) for p in ((-3.55, RY, ZR - .035), (3.55, RY, ZR - .035), (3.55, RY + sgn * EV, zr(RY + sgn * EV) - .015), (-3.55, RY + sgn * EV, zr(RY + sgn * EV) - .015))]
    b.faces.new(v); K.mesh_obj(b, 'ST04_RoofBoard', DARK)
SL = EV / math.cos(math.radians(ANG)) + .05; RW = 7.3
for sgn in (-1, 1):
    o = K.tile_roof('ST04_Roof', RW, SL, ANG, TL, 7 if sgn < 0 else 8, .22, .10, .24)
    me = o.data
    for vv in me.vertices:                                                                  # 簷角起翹：越靠兩端、越靠簷口，翹得越高
        u = vv.co.x; s = max(0, -vv.co.y) / math.cos(math.radians(ANG))
        e = max(0, (s - (SL - 1.4)) / 1.4); q = max(0, (abs(u - RW / 2) - (RW / 2 - 1.5)) / 1.5)
        vv.co.z += .30 * q ** 2.4 * e ** 2
    if sgn < 0: o.location = (-RW / 2, RY, ZR + .06)
    else: o.location = (RW / 2, RY, ZR + .06); o.rotation_euler.z = math.pi
b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=16, radius1=.12, radius2=.12, depth=RW + .1)  # 正脊
for vv in b.verts: vv.co.y *= .9; vv.co.x *= .75
bmesh.ops.rotate(b, verts=b.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'Y')); o = K.mesh_obj(b, 'ST04_Ridge', TL); o.location = (0, RY, ZR + .16)
K.set_tv(o, [R.random() * .6 for _ in o.data.vertices])
for sx in (-1, 1):                                                                          # 脊端捲尾
    pts = []
    for i in range(24):
        t = i / 23; a = -math.pi / 2 + t * 1.6 * math.pi; rr = .17 * (1 - .55 * t)
        pts.append(Vector((sx * (RW / 2 - .05 + .10 * t), RY, ZR + .32 + rr * math.sin(a) * 1.0)) + Vector((sx * rr * math.cos(a) * .5, 0, 0)))
    cu = bpy.data.curves.new('cl', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    cu.bevel_depth = .055; cu.bevel_resolution = 3; cu.use_fill_caps = True
    ro = bpy.data.objects.new('ST04_RidgeCurl', cu); bpy.context.collection.objects.link(ro); ro.data.materials.append(TL)
for sx in (-1, 1):                                                                          # 博風：山牆邊一根竹
    for sgn in (-1, 1): culm(by, (sx * 3.58, RY, ZR + .04), (sx * 3.58, RY + sgn * (EV + .05), zr(RY + sgn * (EV + .05)) + .04), .04)
# 山牆三角：竹牆已經做到屋面下；前廊上方山牆空著（參考圖側面就是空的）

# ---------- 6. 小物：竹凳、陶缸、竹風鈴 ----------
for i in range(5): culm(bx, (-2.15, -1.38 - i * .055, ZB + .44), (-1.05, -1.38 - i * .055, ZB + .44), .024)
for x in (-2.05, -1.15):
    for y in (-1.38, -1.6): culm(bv, (x, y, ZB), (x, y, ZB + .42), .022)
    culm(by, (x, -1.32, ZB + .14), (x, -1.66, ZB + .14), .018)
JAR = bpy.data.materials.new('ST4_Jar'); N, L, B = K.nodes(JAR)
L.new(K.ramp(N, L, K.nz(N, L, 9, 6, .65), [(.3, (.06, .035, .022)), (.7, (.16, .10, .06))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .4
L.new(K.bump(N, L, K.nz(N, L, 30, 6, .6), .3, .003), B.inputs['Normal'])
b = bmesh.new(); prof = [(0, 0), (.16, 0), (.24, .12), (.29, .3), (.27, .48), (.18, .6), (.15, .64), (.17, .68), (.0, .68)]; rows = []
for r_, z_ in prof:
    rows.append([b.verts.new((math.cos(2 * math.pi * i / 32) * r_, math.sin(2 * math.pi * i / 32) * r_, z_)) for i in range(32)])
for r0, r1 in zip(rows, rows[1:]):
    for i in range(32): b.faces.new((r0[i], r0[(i + 1) % 32], r1[(i + 1) % 32], r1[i]))
o = K.mesh_obj(b, 'ST04_Jar', JAR); o.location = (1.45, -2.7, 0)
CL = bpy.data.materials.new('ST4_JarCloth'); N, L, B = K.nodes(CL); L.new(K.ramp(N, L, K.nz(N, L, 25, 6, .6), [(.3, (.28, .22, .14)), (.7, (.40, .33, .22))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=8, radius=.22)
for vv in b.verts:
    vv.co.z = max(vv.co.z, -.03) * .35; a = math.atan2(vv.co.y, vv.co.x)
    if vv.co.z < 0: vv.co.z -= .05 + .03 * math.sin(a * 5); vv.co.xy *= .9
o = K.mesh_obj(b, 'ST04_JarCloth', CL); o.location = (1.45, -2.7, .69)
cx_, cy_, ct = -3.05, -2.60, zr(-2.6) - .02                                                 # 竹風鈴
cu = bpy.data.curves.new('str', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(1)
sp.points[0].co = (cx_, cy_, ct, 1); sp.points[1].co = (cx_, cy_, ct - .95, 1); cu.bevel_depth = .003
so = bpy.data.objects.new('ST04_ChimeString', cu); bpy.context.collection.objects.link(so); so.data.materials.append(CORD)
b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=16, radius1=.09, radius2=.09, depth=.025); o = K.mesh_obj(b, 'ST04_ChimeTop', WDZ); o.location = (cx_, cy_, ct - .2)
for i in range(6):
    a = i * math.pi / 3; ln = .26 + .05 * (i % 3)
    culm(bv, (cx_ + math.cos(a) * .065, cy_ + math.sin(a) * .065, ct - .26), (cx_ + math.cos(a) * .065, cy_ + math.sin(a) * .065, ct - .26 - ln), .016, 8, .2, .25)
K.hewn_box('ST04_ChimeSail', (cx_, cy_, ct - .9), (.012, .06, .13), WDZ, wob=.1)

# ---------- 收尾：把竹子、繩子各合成一個物件 ----------
K.mesh_obj(bv.b, 'ST04_BambooV', BV); K.mesh_obj(bx.b, 'ST04_BambooX', BH); K.mesh_obj(by.b, 'ST04_BambooY', BY_); K.mesh_obj(cd.b, 'ST04_Cords', CORD)
GR = bpy.data.materials.new('ST4_Ground'); N, L, B = K.nodes(GR)
L.new(K.ramp(N, L, K.nz(N, L, 4, 6, .65), [(.3, (.05, .045, .03)), (.7, (.12, .11, .07))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=40, y_segments=40, size=11)
for vv in b.verts: vv.co.z = -.01 + .02 * K.fb((vv.co.x, vv.co.y, 0), .5, 3)
K.mesh_obj(b, 'ST04_Ground', GR)

dg = bpy.context.evaluated_depsgraph_get(); print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST04_BambooHouse_{TAG}.blend', compress=True)
if 'render' in AV:
    bpy.ops.mesh.primitive_cylinder_add(radius=.18, depth=1.75, location=(3.6, -3.4, .875)); bpy.context.object.data.materials.append(bpy.data.materials.new('p'))
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .95, .86); s.data.angle = .012; s.rotation_euler = (math.radians(50), 0, math.radians(-30))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('front', (0, -13, 2.0), (0, 0, 2.0), 35), ('side', (13, .2, 2.2), (0, 0, 2.0), 35), ('q', (8.5, -10.5, 5.0), (0, 0, 1.8), 30), ('close', (-.6, -5.0, 1.8), (-1.2, -1.0, 1.9), 35)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST04_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST04 DONE')
