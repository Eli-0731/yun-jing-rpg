# ST07 舊宅門檻＋門檻下的舊信 v001（故事：那天晚上，她在門檻底下找到一封信。信封沒有封口，紙已經黃了，上面只有一行字：「待我測過資質，便回來。」沒有署名）
#   舊宅＝村裡的 H16（門朝東）；這裡做：老木門檻（中間被踩出凹）、兩個鼓形門枕石、門檻底下露出半截的信封、攤開的信紙（給近看／撿起來用）
#   座標：門檻底面中心＝原點、門檻沿 X、+Y＝屋外、Z 往上；REF_ 開頭的（牆、門框、石階）只給渲染看，搬進村子時不帶
#   先跑 `python st07_text.py` 產生 ST07_letter_ink.png
#   blender -b --factory-startup -P st07_threshold.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST07_threshold_letter/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
VIL = 'village' in AV                     # 村子版（H16 正門）：門洞矮、屋裡地板比門前石板低 19 cm、三級台階下到地面；不做牆（用 H16 自己的）
LZ0, LZ1 = (-.17, 1.78) if VIL else (.02, 2.32)          # 門板底、頂
JZ0, JZ1 = (-.19, 1.92) if VIL else (0., 2.34)           # 門框底、頂
HZ, HL = (1.89, 1.52) if VIL else (2.42, 1.40)           # 門楣中心高、長
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1212); sc = bpy.context.scene


def attr_mix(m, attr, col, rough=None, amt=1.0):
    """在材質的底色後面再接一層：attr（0–1 頂點屬性）越大越接近 col；rough＝那裡的粗糙度"""
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    a = N.new('ShaderNodeAttribute'); a.attribute_name = attr
    src = B.inputs['Base Color'].links[0].from_socket
    L.new(K.mix(N, L, K.mth(N, L, 'MULTIPLY', a.outputs['Fac'], amt), src, col), B.inputs['Base Color'])
    if rough is not None:
        L.new(K.mth(N, L, 'SUBTRACT', B.inputs['Roughness'].default_value, K.mth(N, L, 'MULTIPLY', a.outputs['Fac'], B.inputs['Roughness'].default_value - rough)), B.inputs['Roughness'])


# ---------- 材質 ----------
SILL_COLS = ((.028, .022, .017), (.080, .062, .046), (.15, .118, .086))                 # r2：曬灰的深褐（不是新木的橘紅）
SW = K.old_wood('ST7_SillWood', 'X', SILL_COLS, 1.3)                       # 門檻：深褐老木，裂得多
attr_mix(SW, 'wr', (.115, .092, .07), .55, .8)                                 # 被鞋底磨了幾十年：中間淺、亮
attr_mix(SW, 'dt', (.018, .014, .010), None, .85)                             # 底下和兩端：積灰、發黑
PS = K.stone('ST7_PierStone', K.GRANITE, .12, .55, .5, 110); K.mossify(PS, .7, .25, .25)
PA = bpy.data.materials.new('ST7_Paper'); N, L, B = K.nodes(PA)               # 舊信紙：黃、有水漬、邊緣更深
s1 = K.nz(N, L, 6, 5, .6); s2 = K.nz(N, L, 22, 4, .55)
c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', s1, .7), K.mth(N, L, 'MULTIPLY', s2, .3)), [(.35, (.42, .33, .19)), (.55, (.58, .48, .31)), (.7, (.66, .57, .39))])
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 3.5, 3, .5), .58, .66), .55), c, (.33, .23, .11))   # 水漬圈
eg = N.new('ShaderNodeAttribute'); eg.attribute_name = 'eg'
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', eg.outputs['Fac'], .6), c, (.30, .21, .11))                            # 邊緣：曬黃、手摸髒
ink = N.new('ShaderNodeTexImage'); ink.image = bpy.data.images.load(OUT + 'ST07_letter_ink.png'); ink.image.colorspace_settings.name = 'Non-Color'
uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'ink'; L.new(uv.outputs['UV'], ink.inputs['Vector'])
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', ink.outputs['Color'], .92), c, (.035, .03, .028))                        # 淡了的墨
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .88
B.inputs['Subsurface Weight'].default_value = .15; B.inputs['Subsurface Radius'].default_value = (.6, .45, .3)
L.new(K.bump(N, L, K.nz(N, L, 90, 4, .6), .15, .002), B.inputs['Normal'])
EN = PA.copy(); EN.name = 'ST7_Envelope'                                       # 信封同一種紙（信封沒有字：ink UV 放到圖外）


# ---------- 1. 門檻：一根老木，中間被踩出一個淺凹，底下中段被老鼠和水氣啃出一道縫 ----------
LN, DP, HT = 1.04, .15, .17
NX, NS = 120, 40
b = bmesh.new(); wrl = b.verts.layers.float.new('wr'); dtl = b.verts.layers.float.new('dt'); rings = []
for i in range(NX + 1):
    x = -LN / 2 + LN * i / NX; u = x / (LN / 2)
    dip = .020 * math.exp(-(x / .26) ** 2) + .004 * (1 - u * u)               # 踩出來的凹（中間最深）
    gap = 0                                                                     # r2：底面是直的；縫是整根墊高造成的（兩端有墊木）
    ring = []
    for k in range(NS):
        t = 2 * math.pi * k / NS; ct, st = math.cos(t), math.sin(t)
        e = 2 / 7; y = math.copysign(abs(ct) ** e, ct) * DP / 2; z = math.copysign(abs(st) ** e, st) * HT / 2 + HT / 2
        f = (z - HT / 2) / (HT / 2)
        if f > 0: z -= dip * f ** 1.5; y *= 1 - .10 * math.exp(-(x / .3) ** 2) * f ** 6      # 上面兩條稜磨圓
        else: z += gap * (-f) ** 1.2
        n = K.fb((x * 6, y * 6, z * 6), 1, 4) * .004 + K.fb((x * 1.5, 3.1, 0), 1, 2) * .006
        y += n * (1 if y > 0 else -1); z += n * .5
        v = b.verts.new((x, y, z + .026))                                        # r2：整根墊高 2.6 cm，下面才有縫
        v[wrl] = max(0, f) ** 2 * math.exp(-(x / .3) ** 2) * (1 - abs(y) / DP * .6) + .35 * max(0, f) * max(0, y / (DP / 2)) ** 4
        v[dtl] = max(0, -f) ** .7 * .9 + max(0, abs(u) - .8) * 3
        ring.append(v)
    rings.append(ring)
for i in range(NX):
    for k in range(NS): b.faces.new((rings[i][k], rings[i][(k + 1) % NS], rings[i + 1][(k + 1) % NS], rings[i + 1][k]))
b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
sill = K.mesh_obj(b, 'ST07_Sill', SW)

for sx in (-.45, .45):                                                            # r2：兩端墊木（門檻擱在上面，中間才懸空）
    K.hewn_box('ST07_Shim', (sx, 0, .013), (.09, .12, .026), SW, (0, 0, R.uniform(-.1, .1)), .4)

# ---------- 2. 門枕石：兩個鼓形，方中帶圓（三層：座、鼓、頂） ----------
PROF = [(0, 1.0), (.06, 1.0), (.07, .9), (.085, .84), (.11, .93), (.15, 1.0), (.19, .93), (.215, .84), (.23, .82), (.245, .9), (.29, .9), (.305, .84), (.315, .74)]   # r2：腰收得更深，看得出三層
AX, AY = .12, .14


def pier(name, cx, seed):
    b = bmesh.new(); rows = []; NA = 48
    for z, s in PROF:
        row = []
        for k in range(NA):
            t = 2 * math.pi * k / NA; ct, st = math.cos(t), math.sin(t); e = 2 / 3.2
            x = math.copysign(abs(ct) ** e, ct) * AX * s; y = math.copysign(abs(st) ** e, st) * AY * s
            n = 1 + K.fb((x * 9 + seed, y * 9, z * 9), 1, 4) * .035
            row.append(b.verts.new((cx + x * n, .06 + y * n, z)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(NA): b.faces.new((r0[k], r0[(k + 1) % NA], r1[(k + 1) % NA], r1[k]))
    top = b.verts.new((cx, .06, PROF[-1][0] + .004)); b.faces.new(rows[0][::-1])
    for k in range(NA): b.faces.new((rows[-1][k], rows[-1][(k + 1) % NA], top))
    o = K.mesh_obj(b, name, PS); m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 1
    return o


pier('ST07_PierL', -.62, 1.3); pier('ST07_PierR', .62, 7.1)


# ---------- 3. 信封：沒封口、蓋子翻開，塞在門檻底下的縫裡，一半露出來 ----------
def paper(name, w, h, mat, nx, ny, shape, ink_uv=True):
    """shape(u,v)→(x,y,z)；u,v 0–1；eg＝離邊緣多近"""
    b = bmesh.new(); egl = b.verts.layers.float.new('eg'); uvl = b.loops.layers.uv.new('ink'); V = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / ny; p = shape(u, v)
            vv = b.verts.new(p); vv[egl] = max(0, 1 - min(u, 1 - u, v, 1 - v) * min(w, h) / .012) ** 2; row.append((vv, u, v))
        V.append(row)
    for j in range(ny):
        for i in range(nx):
            q = (V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]); f = b.faces.new([a[0] for a in q])
            for lp, a in zip(f.loops, q): lp[uvl].uv = (a[1], a[2]) if ink_uv else (a[1] * .1 + 2, a[2] * .1 + 2)
    o = K.mesh_obj(b, name, mat); m = o.modifiers.new('t', 'SOLIDIFY'); m.thickness = .0007; m.offset = 0
    return o


EW, EH = .17, .095
def env_body(u, v):
    x = (u - .5) * EW; y = (v - .5) * EH
    z = .0016 + .004 * (abs(u - .5) * 2) ** 3 + .003 * max(0, v - .85) / .15 + .0008 * K.fb((u * 4, v * 4, 0), 1, 2)   # 角翹起、外側邊捲
    return (x, y, z)
def env_flap(u, v):                                                               # 三角蓋：翻到後面（屋內那側），壓在門檻下
    x = (u - .5) * EW * (1 - v * .92); y = -EH / 2 - v * .062
    return (x, y, .0012 + .0006 * v)
eb = paper('ST07_Envelope', EW, EH, EN, 24, 14, env_body, False)
ef = paper('ST07_EnvelopeFlap', EW, .062, EN, 24, 6, env_flap, False)
for o in (eb, ef): o.location = (.05, .095, 0); o.rotation_euler.z = math.radians(-11)
ef.parent = eb; ef.location = (0, 0, 0); ef.rotation_euler.z = 0

# ---------- 4. 攤開的信紙（撿起來近看用；村子裡先藏起來）：三折的折痕 ----------
LW, LH = .18, .26
def letter(u, v):
    fu = abs(((u * 2) % 1) - .5); fv = abs(((v * 3) % 1) - .5)
    z = .0035 * (.5 - fu) + .0025 * (.5 - fv) + .002 * (abs(u - .5) * 2) ** 4 + .0006 * K.fb((u * 5, v * 5, 1), 1, 2)
    return ((u - .5) * LW, (v - .5) * LH, z)
lt = paper('ST07_LetterOpen', LW, LH, PA, 36, 52, letter, True)
lt.location = (.30, .30, 0); lt.rotation_euler.z = math.radians(188)          # 字頭朝屋裡：從屋外看是正的

# ---------- 5. 門前石板（v002）：一整塊花崗石，頂面＝0；門檻、門枕石、信封都擱在上面。前緣磨圓、缺角（參考圖那塊）----------
SL = K.stone('ST7_SlabStone', K.GRANITE, .12, .5, .35, 110); K.mossify(SL, .5, .1, .3)
o = K.cut_stone('ST07_Slab', (1.5, .60, .16), SL, 12, 1.6, .03); bpy.context.view_layer.update()
o.location = (0, .19, -max((o.matrix_world @ Vector(c)).z for c in o.bound_box))

# ---------- 6. 門口（v003）：石砌牆＋剝落灰泥、門框、兩扇拼板舊門（門環）、下一級石階。參考 scene.png ----------
#   門木：灰褐老杉（曬了幾十年、雨水沖過：不是新木的橘色）；牆：下半露石、上半灰泥一塊塊剝掉看得見裡面的石頭；石階：灰色老石，不要花崗石那種黑白芝麻點
DOOR_COLS = ((.011, .009, .007), (.048, .039, .030), (.135, .108, .080))
def door_wood(name, axis):
    m = K.old_wood(name, axis, DOOR_COLS, 1.4)
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    src = B.inputs['Base Color'].links[0].from_socket
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'                                   # 每片板子深淺、冷暖都差一點
    c = K.mix(N, L, 1, src, K.ramp(N, L, at.outputs['Fac'], [(0, (.78, .80, .84)), (.5, (1, 1, 1)), (1, (1.22, 1.12, 1.0))]), 'MULTIPLY')
    wz = K._sep_z(N, L, N.new('ShaderNodeNewGeometry').outputs['Position'])
    low = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', wz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6), .25)), .25, .6)), .7)
    c = K.mix(N, L, low, c, (.028, .024, .02))                                                     # 門腳：雨水濺、發黑
    st = K.mask(N, L, K.nz(N, L, 1, 6, .6, (6, 6, .35)), .55, .7)                                    # 直向雨痕
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', st, .25), c, (.12, .11, .10))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
    return m
DWZ = door_wood('ST7_DoorWood_Z', 'Z'); DWX = door_wood('ST7_DoorWood_X', 'X')
IR = bpy.data.materials.new('ST7_Iron'); N, L, B = K.nodes(IR)
rs = K.mask(N, L, K.nz(N, L, 40, 6, .65), .5, .62)
L.new(K.mix(N, L, rs, K.ramp(N, L, K.nz(N, L, 120, 4, .6), [(.3, (.018, .017, .016)), (.7, (.05, .045, .04))]), (.15, .07, .03)), B.inputs['Base Color'])
L.new(K.mth(N, L, 'ADD', .45, K.mth(N, L, 'MULTIPLY', rs, .4)), B.inputs['Roughness']); B.inputs['Metallic'].default_value = .7
L.new(K.bump(N, L, K.nz(N, L, 90, 5, .6), .5, .002), B.inputs['Normal'])

for x in (-.52, .52): K.hewn_box('ST07_Jamb', (x, -.02, (JZ0 + JZ1) / 2), (.17, .22, JZ1 - JZ0), DWZ, wob=.5)
K.hewn_box('ST07_Head', (0, -.02, HZ), (HL, .24, .18), DWX, wob=.5)

def leaf(name, x0, w, hinge_side):
    """一扇門：4 片直板（寬窄不一、板縫 4 mm、有一點翹）＋背面兩根橫帶＋正面門環。x0＝靠中間那邊的 x"""
    bm = bmesh.new(); tv = []; n = 4; ws = [R.uniform(.8, 1.2) for _ in range(n)]; ws = [w * a / sum(ws) for a in ws]
    xs = x0
    for i, bw in enumerate(ws):
        k = R.random(); sd = R.uniform(0, 99)
        r = bmesh.ops.create_cube(bm, size=1)['verts']
        for v in r:
            p = v.co.copy(); z = (p.z + .5) * (LZ1 - LZ0 - .02)
            v.co = Vector((xs + hinge_side * ((p.x + .5) * (bw - .004) + .002), p.y * (.045 + .006 * K.fb((sd, z, 0), 1, 2)), LZ0 + z))
            tv.append(k)
        xs += hinge_side * bw
    o = K.mesh_obj(bm, name, DWZ, smooth=False); K.set_tv(o, tv)
    # 細分出面再扭一下，板面不平
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    tvl = bm.verts.layers.float.get('tv')
    for v in bm.verts:
        v.co.y += .004 * K.fb(v.co * 3, 1, 3) + .0015 * K.fb(v.co * 25, 1, 2)
        if abs(v.co.z - (LZ1 - .02)) < .01 or v.co.z < LZ0 + .01: v.co.y += .003 * K.fb(v.co * 40, 1, 2)
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    o.location.y = -.13
    xc = x0 + hinge_side * w / 2
    for z in (LZ0 + .21 * (LZ1 - LZ0), LZ0 + .77 * (LZ1 - LZ0)): K.hewn_box(name + '_Batten', (xc, -.13 - .045, z), (w - .04, .035, .11), DWX, wob=.3)     # 背面橫帶
    # 門環：圓形鐵座＋環＋頂釘
    cx = x0 + hinge_side * .085; cz = LZ0 + .5 * (LZ1 - LZ0); y = -.13 + .024
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.055, depth=.008, location=(cx, y + .004, cz), rotation=(math.pi / 2, 0, 0)); p = bpy.context.object; p.name = name + '_RingPlate'; p.data.materials.append(IR)
    bpy.ops.mesh.primitive_torus_add(major_radius=.042, minor_radius=.0055, major_segments=32, minor_segments=8, location=(cx, y + .016, cz - .05), rotation=(math.pi / 2 - .12, 0, 0)); r = bpy.context.object; r.name = name + '_Ring'; r.data.materials.append(IR)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.016, location=(cx, y + .01, cz)); s = bpy.context.object; s.name = name + '_RingBoss'; s.scale.y = .6; s.data.materials.append(IR)
    for zz in (LZ0 + .21 * (LZ1 - LZ0), LZ0 + .77 * (LZ1 - LZ0)):                                                                         # 釘橫帶的鐵釘頭
        for xx in (.06, w - .06):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=.009, location=(x0 + hinge_side * xx, y + .001, zz)); s = bpy.context.object; s.name = name + '_Nail'; s.scale.y = .5; s.data.materials.append(IR)
    return o
leaf('ST07_LeafL', -.028, .42, -1); leaf('ST07_LeafR', .028, .42, 1)

# 牆：石砌牆身（K.rubble_wall，正面原本朝 −Y → 轉 180° 朝屋外 +Y）＋外面一層會剝落的灰泥殼（K.plaster_shell，真的有厚度和缺口）
def worn_stone(name, lo, hi, moss=.6):
    """老灰石（台階、門枕石、牆腳石）：低對比的大塊深淺＋小坑＋凹處積髒、稜角磨亮＋雨水往下的深色水痕。不用 K.stone 的芝麻點（那是花崗石）"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 2.2, 8, .62, None, ob), [(.3, lo), (.72, hi)])
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 9, 6, .6, None, ob), [(.35, (.86, .86, .87)), (.65, (1.10, 1.09, 1.07))]), 'MULTIPLY')
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 160, 3, .6, None, ob), [(.3, (.9, .9, .9)), (.7, (1.08, 1.08, 1.08))]), 'MULTIPLY')
    g = K.mth(N, L, 'ADD', 1, K.mth(N, L, 'ADD', K._grains(N, L, ob, 220, -.16, .16), K.mth(N, L, 'ADD', K._grains(N, L, ob, 520, -.14, .14), K._grains(N, L, ob, 90, -.07, .07))))
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3): L.new(g, cb.inputs[q])
    c = K.mix(N, L, 1, c, cb.outputs[0], 'MULTIPLY')                                                   # v006：細顆粒（看得見石頭的質地，但不是花崗石的黑白大點）
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 45; L.new(ob, vo.inputs['Vector'])
    pit = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .04, .12)), K.mask(N, L, K.nz(N, L, 5, 3, .5, None, ob), .45, .6))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', pit, .8), c, (.035, .033, .03))
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = K.mix(N, L, 1, c, K.ramp(N, L, pt, [(.44, (.5, .48, .45)), (.5, (1, 1, 1)), (.57, (1.25, 1.24, 1.2))]), 'MULTIPLY')
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 1.4, 5, .6, (5, 5, .4), ob), [(.5, (1, 1, 1)), (.75, (.62, .6, .55))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'ADD', .78, K.mth(N, L, 'MULTIPLY', pit, .15)), B.inputs['Roughness'])
    L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'SUBTRACT', K.nz(N, L, 30, 8, .7, None, ob), K.mth(N, L, 'MULTIPLY', pit, .6)), K.mth(N, L, 'MULTIPLY', g, .5)), .85, .01), B.inputs['Normal'])
    K.mossify(m, moss, .12, .1)
    return m
WS = worn_stone('ST7_WallStone', (.075, .068, .058), (.20, .185, .16), .4)
MO = bpy.data.materials.new('ST7_Mortar'); N, L, B = K.nodes(MO); L.new(K.ramp(N, L, K.nz(N, L, 8, 6, .65), [(.3, (.05, .042, .032)), (.7, (.11, .095, .075))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .97
PL = K.plaster_mat('ST7_Plaster', tint=(.62, .58, .50)); K.mossify(PL, .15, .3, .4)
def age_plaster(m):
    """v007：灰泥變舊（參考圖：灰白帶黃、大片灰褐斑、牆腳往上的灰綠濕氣、屋簷下往下流的深色水痕）"""
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    src = B.inputs['Base Color'].links[0].from_socket
    wp = N.new('ShaderNodeNewGeometry').outputs['Position']; wz = K._sep_z(N, L, wp)
    c = K.mix(N, L, 1, src, K.ramp(N, L, K.nz(N, L, 1.1, 6, .62, None, wp), [(.38, (.45, .43, .39)), (.58, (.85, .84, .8)), (.75, (1.05, 1.03, .98))]), 'MULTIPLY')        # 大片灰褐斑
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 12, 5, .65, None, wp), [(.52, (1, 1, 1)), (.66, (.55, .5, .43))]), 'MULTIPLY')                                    # 手掌大的髒點
    damp = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', wz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 2.5, 5, .6, None, wp), .5)), .7, 1.4))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', damp, .8), c, (.2, .21, .16))                                                                                            # 牆腳往上的灰綠濕氣
    rain = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 5, .6, (9, 9, .5), wp), .56, .74), K.mask(N, L, wz, 1.2, 2.8))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', rain, .75), c, (.22, .2, .17))                                                                                           # 屋簷下往下流的水痕
    L.new(c, B.inputs['Base Color'])
age_plaster(PL)
def wall(name, x0, x1, z0, z1, peel, seed):
    w = x1 - x0
    o = K.rubble_wall(name + '_Stone', w, z1 - z0, WS, seed, t=.3); o.rotation_euler.z = math.pi; o.location = (x1, -.035, z0)
    bb = bmesh.new(); bmesh.ops.create_cube(bb, size=1); bmesh.ops.scale(bb, vec=(w, .2, z1 - z0), verts=bb.verts); m = K.mesh_obj(bb, name + '_Mortar', MO, False); m.location = ((x0 + x1) / 2, -.035 - .16, (z0 + z1) / 2)   # 石縫後面的泥漿，看不到天
    s = K.plaster_shell(name + '_Plaster', w, z1 - max(z0, .55), PL, seed + 3, .012, .02, (), peel, -.024); s.rotation_euler.z = math.pi; s.location = (x1, -.035, max(z0, .55))
if not VIL: wall('ST07_WallL', -2.4, -.62, -.2, 3.0, -.14, 4); wall('ST07_WallR', .62, 2.4, -.2, 3.0, -.11, 9); wall('ST07_WallTop', -.62, .62, 2.52, 3.0, -.2, 13)

# 石階：灰色老石（低對比、顆粒細、有坑和苔），門枕石、門前石板一起換掉花崗石的芝麻點
GS = worn_stone('ST7_StepStone', (.095, .092, .086), (.215, .21, .198), .65)
for nm in ('ST07_Slab', 'ST07_PierL', 'ST07_PierR'):
    bpy.data.objects[nm].data.materials[0] = GS
STEPS = ((.45, -.205, 1.0, .48, 1.75), (1.17, -.43, .52, .32, 1.95)) if VIL else ((.7, -.16, .55, .2, 1.9),)   # (中心 y, 頂面, 深, 厚, 寬)：村子版兩級，H16 地面約 −0.69
for i, (cy, top, dp, hh, wd) in enumerate(STEPS):
    o = K.cut_stone('ST07_Step' + ('', '2')[i], (wd, dp, hh), GS, 5 + i * 6, 1.4, .03); bpy.context.view_layer.update(); o.location = (0, cy, top - max((o.matrix_world @ Vector(c)).z for c in o.bound_box))
bpy.data.objects['ST07_LetterOpen'].hide_render = True                                              # 信先不做（12/12 使用者：先做門口）

GS0 = GS
GD = bpy.data.materials.new('REF_GroundM'); N, L, B = K.nodes(GD); L.new(K.ramp(N, L, K.nz(N, L, 3, 6, .65), [(.3, (.07, .06, .045)), (.7, (.16, .14, .10))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=4); o = K.mesh_obj(bb, 'REF_Ground', GD); o.location = (0, 2, -.2)
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=.6); o = K.mesh_obj(bb, 'REF_Floor', GS0); o.location = (0, -.55, -.2)

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ST07')))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST07_ThresholdLetter_{TAG}.blend', compress=True)
if 'render' in AV:
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .72, .9, 1); bg.inputs[1].default_value = .8
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.5; s.data.color = (1, .86, .7); s.data.angle = .02; s.rotation_euler = (math.radians(66), 0, math.radians(160))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('front', (0, 3.0, 1.5), (0, 0, .7), 32), ('q', (1.3, 1.5, .9), (0, .1, .1), 35), ('gap', (.25, .75, .12), (.03, .02, .02), 45), ('wide', (.9, 4.2, 1.6), (0, 0, 1.15), 28)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST07_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST07 DONE')
