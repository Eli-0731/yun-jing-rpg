# ST06 碎瓦堆＋刻字瓦 v001（故事：她在屋後的碎瓦堆裡翻到一片瓦，瓦背刻著「戊辰年，此屋曾住過一位客人」）
#   放在 ST05 舊宅後院左後角（後牆、左牆的牆角），旁邊是後門石板路的盡頭
#   座標：牆角在原點；後牆內面＝y=0（牆往 +Y），左牆內面＝x=0（牆往 −X）；瓦堆往 +X、−Y 散開。REF_ 開頭的只給渲染看
#   先跑 `python st06_carve.py` 做刻字高度圖
#   blender -b --factory-startup -P st06_pile.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
OUT = A1 + 'story/ST06_tile_pile/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
FL = {}; exec(compile(open(A1 + 'field_lib.py', encoding='utf-8').read(), A1 + 'field_lib.py', 'exec'), FL)
R = random.Random(1206); sc = bpy.context.scene


# ---------- 材質 ----------
def tile_material(name, carve=None, moss=.55):
    """舊青瓦：每片深淺不同（tv）、斷口是比較淺的灰黃陶胎（rim）、貼地的地方沾土、朝上的面長苔和地衣"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    tv = N.new('ShaderNodeAttribute'); tv.attribute_name = 'tv'
    rim = N.new('ShaderNodeAttribute'); rim.attribute_name = 'rim'
    c = K.ramp(N, L, tv.outputs['Fac'], [(0, (.014, .015, .016)), (.5, (.027, .027, .028)), (.8, (.042, .040, .037)), (1, (.07, .055, .042))])
    c = K.mix(N, L, .7, c, K.ramp(N, L, K.nz(N, L, 26, 8, .7), [(.3, (.5, .5, .5)), (.7, (1.2, 1.18, 1.14))]), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 7, 5, .6), .4, .65), .6), c, (.055, .042, .03))                      # 舊瓦沾土泛褐
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 60, 4, .5), .65, .69), .3), c, (.2, .2, .18))           # 灰白地衣點（少）
    brk = K.ramp(N, L, K.nz(N, L, 90, 5, .6), [(.3, (.13, .115, .095)), (.7, (.22, .19, .155))])                                 # 斷口：陶胎
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, rim.outputs['Fac'], .3, .7), .85), c, brk)
    if carve:
        tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(carve); tx.image.colorspace_settings.name = 'Non-Color'
        uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; L.new(uv.outputs[0], tx.inputs['Vector'])
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', tx.outputs['Color'], .55), c, (.16, .15, .135))                                   # 刻痕裡露出淺一點的陶胎，積了灰
        h = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', tx.outputs['Color'], -1.0), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 120, 6, .6), .25))
        L.new(K.bump(N, L, h, 1.0, .0015), B.inputs['Normal'])
    else:
        L.new(K.bump(N, L, K.nz(N, L, 120, 8, .6), .45, .002), B.inputs['Normal'])
    wz = K._sep_z(N, L, N.new('ShaderNodeNewGeometry').outputs['Position'])                                                    # 世界高度：靠地的地方沾泥
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', wz, -1), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 4, .6), .08)), -.16, -.02), .85), c, (.065, .05, .035))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .82
    K.mossify(m, moss, .0, .0, ((.035, .045, .012), (.14, .15, .04)))
    return m


TM = tile_material('ST6_Tile')
CM = tile_material('ST6_CarvedTile', OUT + 'ST06_carve.png', .2)                                   # 刻字瓦被翻動過，苔少
BR = K.stone('ST6_Brick', ((.07, .035, .022), (.20, .11, .07)), .03, .45, .2, 60)                                                 # 舊紅磚（參考圖）
SOIL = FL['M_SOIL']
LV = K.leaf_mat('ST6_DeadLeaf', (.045, .028, .012), (.11, .07, .03), (.14, .09, .045), 6, .15, .3)


# ---------- 瓦片產生器：一張曲面＋斷口，再加厚 ----------
def shell(name, kind, nu, nv, cuts, mat, tvv, carve=None):
    """kind：'pan' 板瓦（寬 .22、長 .25、凹 .035）／'cov' 筒瓦（半圓 r .07、長 .26）。cuts＝[(nx, ny, c, 種子)]：留 nx*u+ny*v>c 那邊（u、v 0–1），斷口鋸齒"""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); V = {}
    def keep(u, v):
        for nx, ny, cc, sd in cuts:
            t = -ny * u + nx * v
            j = .035 * math.sin(t * 23 + sd) + .022 * math.sin(t * 57 + sd * 3) + .012 * math.sin(t * 131 + sd * 7)
            if nx * u + ny * v - cc + j < 0: return False
        return True
    def P(u, v):
        if kind == 'pan':
            W = .22 * (1 + .08 * (v - .5)); x = (u - .5) * W; return Vector((x, v * .25, .05 * (2 * x / W) ** 2))
        th = math.pi * u; r = .07 * (1 + .06 * (v - .5)); return Vector((r * math.cos(th), v * .26, r * math.sin(th)))
    for i in range(nu + 1):
        for j in range(nv + 1):
            V[i, j] = bm.verts.new(P(i / nu, j / nv))
    for i in range(nu):
        for j in range(nv):
            if not keep((i + .5) / nu, (j + .5) / nv): continue
            f = bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): lp[uvl].uv = (a / nu, b / nv)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    rr = random.Random(hash(name) & 0xffff)
    bv = [v for v in bm.verts if v.is_boundary]                                               # 斷口：先輕輕抖，再沿邊界抹平（去掉一格一格的階梯）
    for v in bv: v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-.3, .3))) * .0015
    for _ in range(4):
        new = {}
        for v in bv:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2: new[v] = v.co * .4 + (nb[0].co + nb[1].co) * .3
        for v, c in new.items(): v.co = c
    if carve is not None:                                                                    # 刻字：在凸面（瓦背）往下壓
        for f in bm.faces:
            for lp in f.loops:
                u, v = lp[uvl].uv; px = carve[min(carve.shape[0] - 1, int(v * carve.shape[0])), min(carve.shape[1] - 1, int(u * carve.shape[1]))]
                lp.vert.co.z += px * .0016 * (1 if lp.vert.tag is False else 0); lp.vert.tag = True             # 先往 +z，等一下整片翻面就變成往下刻
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat)
    vg = o.vertex_groups.new(name='rim')
    m = o.modifiers.new('sol', 'SOLIDIFY'); m.thickness = .017 if kind == 'pan' else .015; m.offset = -1 if carve is None else 1; m.rim_vertex_group = 'rim'; m.use_even_offset = True
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='sol'); o.select_set(False)
    w = np.zeros(len(me.vertices), np.float32)
    for v in me.vertices:
        for g in v.groups:
            if g.group == vg.index: w[v.index] = g.weight
    me.attributes.new('rim', 'FLOAT', 'POINT').data.foreach_set('value', w); o.vertex_groups.clear()
    K.set_tv(o, [tvv] * len(me.vertices))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.origin_set(type='ORIGIN_CENTER_OF_MASS', center='MEDIAN'); o.select_set(False)
    return o


def cap(name, mat, tvv):
    """瓦當：圓片正面有一圈邊、中間乳釘、八瓣花（磨得很平了），後面連著一小截斷掉的筒瓦"""
    bm = bmesh.new(); RD = .075; NR, NT = 18, 48; rings = []
    def h(r, t):
        q = r / RD
        return .006 * math.exp(-((q - .9) / .06) ** 2) + .007 * math.exp(-(q / .16) ** 2) + .0035 * math.exp(-((q - .52) / .2) ** 2) * max(0, math.cos(4 * t)) ** 3
    ctr = bm.verts.new((0, 0, h(0, 0)))
    for i in range(1, NR + 1):
        r = RD * i / NR; rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / NT), r * math.sin(2 * math.pi * k / NT), h(r, 2 * math.pi * k / NT))) for k in range(NT)])
    for k in range(NT): bm.faces.new((ctr, rings[0][k], rings[0][(k + 1) % NT]))
    for i in range(NR - 1):
        for k in range(NT): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % NT], rings[i][(k + 1) % NT]))
    back = [bm.verts.new((v.co.x, v.co.y, -.014)) for v in rings[-1]]
    for k in range(NT): bm.faces.new((rings[-1][k], back[k], back[(k + 1) % NT], rings[-1][(k + 1) % NT]))
    bm.faces.new(back[::-1])
    L_ = random.Random(len(name)).uniform(.03, .09); prev = None                             # 後面那截筒瓦（上半圓）
    for j in range(5):
        z = -.014 - L_ * j / 4; ring = []
        for k in range(13):
            th = math.pi * k / 12; rr_ = RD * (.97 if j < 4 else .97 + .0)
            ring.append(bm.verts.new((rr_ * math.cos(th), rr_ * math.sin(th) * (1 - .0), z + (random.uniform(-.008, .008) if j == 4 else 0))))
        if prev:
            for k in range(12): bm.faces.new((prev[k], ring[k], ring[k + 1], prev[k + 1]))
        prev = ring
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat)
    me.attributes.new('rim', 'FLOAT', 'POINT').data.foreach_set('value', np.zeros(len(me.vertices), np.float32)); K.set_tv(o, [tvv] * len(me.vertices))
    m = o.modifiers.new('sol', 'SOLIDIFY'); m.thickness = .01; m.offset = -1                 # 只讓那截筒瓦有厚度（圓片本身已經是實心）
    return o


def cuts_for(t, rr):
    if t == 'whole': return []
    if t == 'half': a = rr.uniform(-.5, .5); return [(math.sin(a), math.cos(a), rr.uniform(.35, .65) * math.cos(a) + .5 * math.sin(a), rr.uniform(0, 9))]
    if t == 'corner': a = rr.uniform(.5, 1.1) * rr.choice((1, -1)); return [(math.sin(a), math.cos(a), rr.uniform(.45, .75), rr.uniform(0, 9))]
    a = rr.uniform(0, 6.28); b = a + rr.uniform(1.6, 2.6)                                    # 'shard'：兩刀
    return [(math.cos(a), math.sin(a), math.cos(a) * .5 + math.sin(a) * .5 - rr.uniform(.05, .2), rr.uniform(0, 9)), (math.cos(b), math.sin(b), math.cos(b) * .5 + math.sin(b) * .5 - rr.uniform(.05, .2), rr.uniform(0, 9))]


# ---------- 地上的土堆（瓦堆底下積的土）----------
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=70, y_segments=56, size=1, calc_uvs=True); bmesh.ops.scale(bm, vec=(1.0, .8, 1), verts=bm.verts); bmesh.ops.translate(bm, vec=(.85, -.7, 0), verts=bm.verts)
for v in bm.verts:
    x, y = v.co.x, v.co.y; d = math.hypot((x - .05) / 1.3, (y + .05) / 1.0)                  # 圓頂土丘：牆角最高、往外攤平
    v.co.z = .40 * max(0, 1 - d * d) ** 1.3 + .025 * K.fb((x, y, 0), 6) + .012 * K.fb((x, y, 3), 18) - .01
    v.co.x = max(v.co.x, .005); v.co.y = min(v.co.y, -.005)
MOUND = K.mesh_obj(bm, 'ST06_Mound', SOIL)

# ---------- 碎片：瓦、筒瓦、瓦當、半塊磚；從牆角上方丟下去，用剛體模擬堆起來 ----------
pieces = []
for k in range(96):
    rr = random.Random(k * 31 + 7); t = rr.choices(('whole', 'half', 'corner', 'shard'), (2, 5, 3, 2))[0]
    kind = 'cov' if rr.random() < .3 else 'pan'
    pieces.append(shell(f'ST06_Tile{k:02d}', kind, 30 if kind == 'pan' else 26, 34, cuts_for(t, rr), TM, rr.random()))
for k in range(2): pieces.append(cap(f'ST06_Cap{k}', TM, R.uniform(.3, .9)))
for k in range(7):
    s = (R.uniform(.1, .22), R.uniform(.105, .115), R.uniform(.045, .055)); pieces.append(K.cut_stone(f'ST06_Brick{k}', s, BR, 60 + k, 1.6, .012))
for o in [o for o in pieces if len(o.data.vertices) < 40]: pieces.remove(o); bpy.data.objects.remove(o)      # 兩刀切光的碎片不要
print('PIECES', len(pieces), flush=True)
R.shuffle(pieces)
# 刻字瓦：最後才放，落在堆頂，瓦背（刻字那面）朝上
img = bpy.data.images.load(OUT + 'ST06_carve.png'); px = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)[:, :, 0]
CT = shell('ST06_CarvedTile', 'pan', 132, 150, [], CM, .45, px)
for v in CT.data.vertices: v.co.z = -v.co.z                                                    # 翻成凸面朝上（刻字那面）
fb_ = bmesh.new(); fb_.from_mesh(CT.data); bmesh.ops.reverse_faces(fb_, faces=fb_.faces); fb_.to_mesh(CT.data); fb_.free()

# 牆（渲染用；瓦片也不能穿進去）
WS = K.wallstone_mat('ST6_WallStone'); K.mossify(WS, .9, .15)
wb = K.rubble_wall('REF_BackWall', 2.6, .95, WS, 11, .42, .18, .38); wb.location = (-.45, .21, 0)
wl = K.rubble_wall('REF_LeftWall', 2.2, .95, WS, 12, .42, .18, .38); wl.location = (-.21, -1.0, 0); wl.rotation_euler.z = math.pi / 2
bpy.context.view_layer.update()
for o in (wb, wl):                                                                           # 牆的內面要剛好在 x=0／y=0：量實際範圍再推
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if o is wb: o.location.y += -min(w.y for w in ws)
    else: o.location.x += -max(w.x for w in ws)
gb = bmesh.new(); bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=6, calc_uvs=True); GROUND = K.mesh_obj(gb, 'REF_Ground', SOIL); GROUND.location.z = -.01

# ---------- 一片一片丟上去：射線找下面的面，順著斜度躺下，最低點剛好碰到（不穿插）----------
# （試過 Bullet 剛體：薄的彎瓦一碰就彈飛，見 st06_pile_sim_try.py）
for o in pieces + [CT]: o.hide_viewport = True
bpy.context.view_layer.update()
from mathutils.bvhtree import BVHTree
MB = BVHTree.FromObject(MOUND, bpy.context.evaluated_depsgraph_get())
hits_ = [0]; PLACED = []                                                                     # 已放好的每片一棵 BVH（場景射線會打到還沒放的自己）
def cast(p):
    dn = Vector((0, 0, -1)); best = (None, None)
    loc, n, i_, d_ = MB.ray_cast(p, dn)
    if loc is not None: best = (loc, n)
    for bv, x0, x1, y0, y1, z0 in PLACED:
        if x0 <= p.x <= x1 and y0 <= p.y <= y1 and z0 < p.z:
            loc, n, i_, d_ = bv.ray_cast(p, dn)
            if loc is not None and (best[0] is None or loc.z > best[0].z): best = (loc, n)
    if best[0] is None: return Vector((p.x, p.y, -.01)), Vector((0, 0, 1))
    return best
def settle(o):
    me = o.data; mw = o.matrix_world; vs = [mw @ v.co for v in me.vertices]
    PLACED.append((BVHTree.FromPolygons(vs, [tuple(q.vertices) for q in me.polygons]), min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs), min(v.z for v in vs)))
def drop(o, x, y, flip, spin, fixed=None):
    ns = Vector((0, 0, 0)); c = 0
    for dx, dy in ((0, 0), (.09, 0), (-.09, 0), (0, .09), (0, -.09)):                           # 底下那塊的平均斜度
        loc, n, i_, d_ = MB.ray_cast(Vector((x + dx, y + dy, 5)), Vector((0, 0, -1)))            # 斜度只看土丘：瓦片順著土丘鋪
        if loc is not None: ns += n if n.z > 0 else -n; c += 1
    nrm = (ns / max(c, 1)).normalized() if c else Vector((0, 0, 1))
    nrm = (nrm + Vector((R.uniform(-.17, .17), R.uniform(-.17, .17), 0))).normalized()
    if fixed is not None: nrm = Vector((0, 0, 1))
    rot = (fixed if fixed is not None else Matrix.Identity(3)) @ Vector((0, 0, 1)).rotation_difference(nrm).to_matrix() @ Matrix.Rotation(spin, 3, 'Z') @ (Matrix.Rotation(math.pi, 3, 'X') if flip else Matrix.Identity(3))
    o.matrix_world = Matrix.Translation((x, y, 4)) @ rot.to_4x4()
    me = o.data; idx = range(0, len(me.vertices), max(1, len(me.vertices) // 160))
    def gaps():
        vs_ = [o.matrix_world @ me.vertices[i].co for i in idx]; g_ = []
        for v in vs_:
            loc, n = cast(v - Vector((0, 0, .0005))); g_.append(v.z - loc.z if loc is not None else 9)
        return vs_, g_
    vs, g = gaps(); hits_[0] = sum(1 for x_ in g if x_ < 9); o.location.z -= min(g) - .001; o.matrix_world = Matrix.Translation(o.location) @ o.matrix_world.to_quaternion().to_matrix().to_4x4()
    tot = 0.0
    for it in range(0):                                                                        # 不再自由傾倒（r3 試過：堆邊的瓦會立起來）                                             # 傾倒：繞著碰到的那點，往懸空那側轉，直到再碰到第二點
        vs, g = gaps(); k0 = min(range(len(g)), key=g.__getitem__); cpt = vs[k0]
        cen = sum(vs, Vector()) / len(vs); cg = sum(g) / len(g)
        if cg < .012: break
        d = cen - cpt; d.z = 0
        if d.length < .01: break
        ax = d.normalized().cross(Vector((0, 0, 1)))
        ang = min(math.radians(6), math.atan2(cg, d.length) * .6, math.radians(30) - tot)       # 最多倒 30°（堆邊的瓦不能倒到立起來）
        if ang < .01: break
        tot += ang
        M = Matrix.Translation(cpt) @ Matrix.Rotation(-ang, 4, ax) @ Matrix.Translation(-cpt)
        old = o.matrix_world.copy(); o.matrix_world = M @ o.matrix_world; bpy.context.view_layer.update()
        vs2, g2 = gaps()
        if min(g2) < -.004:                                                                    # 轉過頭插進去了：退回、改小角度再試一次就停
            o.matrix_world = old; bpy.context.view_layer.update(); break
        o.location.z -= min(g2) - .001; bpy.context.view_layer.update()
    vs = [o.matrix_world @ me.vertices[i].co for i in idx]
    mnx = min(v.x for v in vs); mxy = max(v.y for v in vs)                                     # 不要穿進牆
    if mnx < .01: o.location.x += .01 - mnx
    if mxy > -.01: o.location.y += -.01 - mxy
    o.matrix_world = Matrix.Translation(o.location) @ o.matrix_world.to_quaternion().to_matrix().to_4x4()
    c_ = o.matrix_world.translation; loc, n, i_, d_ = MB.ray_cast(Vector((c_.x, c_.y, 5)), Vector((0, 0, -1)))
    return c_.z - (loc.z if loc is not None else 0)                                            # 離土丘表面多高
caps = [o for o in pieces if o.name.startswith('ST06_Cap')]
for o in pieces:
    if o in caps: continue
    best = None; fl, sp = R.random() < .5, R.uniform(0, 6.28)
    for tr in range(30):                                                                       # 只填低處：離土丘超過 7.5 cm 就換個地方（不然會越疊越高變成塔）
        while True:                                                                            # 撒在土丘上，靠牆角密一點
            x, y = R.uniform(.16, 1.3), R.uniform(-1.0, -.16); d = math.hypot(x / 1.3, y / 1.0)
            if R.random() < 1.15 - d * d: break
        h = drop(o, x, y, fl, sp)
        if best is None or h < best[0]: best = (h, o.matrix_world.copy())
        if h < .075: break
    o.matrix_world = best[1]; o.hide_viewport = False; settle(o)
for o, (x, y) in zip(caps, ((.52, -1.02), (.74, -.97))):                                     # 兩個瓦當立在堆的前緣，花面朝外
    drop(o, x, y, False, 0, Matrix.Rotation(math.radians(78), 3, 'X') @ Matrix.Rotation(R.uniform(-.3, .3), 3, 'Z')); o.hide_viewport = False; settle(o)
drop(CT, .5, -.42, False, math.radians(-28)); CT.hide_viewport = False; bpy.context.view_layer.update(); print('CT hits', hits_[0], flush=True)
up = (CT.matrix_world.to_3x3() @ Vector((0, 0, 1))).z
print('DROP done; carved tile at', tuple(round(v, 2) for v in CT.location), 'up', round(up, 2), 'pile top', round(max(o.location.z for o in pieces), 2), flush=True)

# ---------- 碎片合成一個物件（刻字瓦單獨，之後遊戲裡要能撿）----------
bpy.ops.object.select_all(action='DESELECT')
for o in pieces:
    for m in o.modifiers:
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier=m.name)
    o.select_set(True)
tiles = [o for o in pieces if o.name.startswith(('ST06_Tile', 'ST06_Cap'))]; bricks = [o for o in pieces if o.name.startswith('ST06_Brick')]
for grp, nm in ((tiles, 'ST06_TilePile'), (bricks, 'ST06_Bricks')):
    bpy.ops.object.select_all(action='DESELECT')
    for o in grp: o.select_set(True)
    bpy.context.view_layer.objects.active = grp[0]; bpy.ops.object.join(); grp[0].name = nm

# ---------- 草、枯葉 ----------
dg = bpy.context.evaluated_depsgraph_get()
def hit(x, y):
    ok, loc, n, i, ob, m = sc.ray_cast(dg, Vector((x, y, 3)), Vector((0, 0, -1)))
    return (loc, ob.name) if ok else (None, None)
weed = FL['grass_tuft'](16, 18, (.05, .15), (.46, .46, .24)); pts = []
for _ in range(400):
    if len(pts) >= 28: break
    x, y = R.uniform(0, 1.6), R.uniform(-1.3, 0)
    loc, nm = hit(x, y)
    if loc is None or nm.startswith(('REF_Back', 'REF_Left', 'ST06_Carved')): continue
    if nm == 'ST06_Mound' or nm == 'REF_Ground' or R.random() < .25: pts.append(((loc.x, loc.y, loc.z - .01), R.uniform(0, 6.28), R.uniform(.6, 1.4)))
FL['scatter_copies'](weed, pts)
lb = K.LeafBuf(); n = 0
for _ in range(600):
    if n >= 36: break
    x, y = R.uniform(0, 1.5), R.uniform(-1.2, 0); loc, nm = hit(x, y)
    if loc is None or nm.startswith(('REF_Back', 'REF_Left', 'ST06_Carved')): continue
    a = R.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); g = R.uniform(.7, 1.3)
    lb.leaf(loc + Vector((0, 0, .0015)), d, s, Vector((0, 0, 1)), R.uniform(.05, .09), R.uniform(.015, .025), K.OVAL, .25, R.uniform(-.3, .3), -.05, (g, g, g), (g * 1.1, g, g * .9), 6, 2); n += 1
lb.build('ST06_Leaves', LV)

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and not o.name.startswith('REF_')), flush=True)
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST06_TilePile_{TAG}.blend', compress=True)

# ---------- 渲染 ----------
if 'render' in AV:
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.55, .65, .8, 1); bg.inputs[1].default_value = .9
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.0; sun.data.angle = .02; sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices(); sc.cycles.device = 'GPU'
    bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    ct = CT.location
    for nm, loc, tg, ln in (('front', (1.9, -2.3, 1.15), (.55, -.45, .2), 32), ('top', (.75, -1.0, 2.2), (.55, -.45, .1), 30),
                            ('tile', (ct.x + .25, ct.y - .32, ct.z + .45), tuple(ct), 50)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST06_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('DONE', flush=True)
