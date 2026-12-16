# ---- 12/05 屋頂重做（核心組）：照設計圖的舊陶瓦——一片片半圓筒瓦、凹板瓦，深褐黑、縫裡長苔；屋面微凹、兩端翹起；屋脊是疊瓦，不是厚盒子 ----
#   reroof(objs, MW, key)：objs＝一棟房子的物件，MW＝房子本地→世界；單獨測：blender -b --factory-startup -P house_day.py -- gen2/H15.blend out roof
import bpy, bmesh, math, random, sys
import numpy as np
from mathutils import Vector, Matrix, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
PIT, TW, EXPO, TLEN = .30, .20, .185, .275      # 溝距、筒瓦寬、每排露出、瓦長


def _tile_mat():
    m = bpy.data.materials.get('QX_OldTile')
    if m: return m
    m = bpy.data.materials.new('QX_OldTile'); N, L, B = K.nodes(m); rnd = N.new('ShaderNodeObjectInfo').outputs['Random']; ge = N.new('ShaderNodeNewGeometry'); P = ge.outputs['Position']; oc = N.new('ShaderNodeTexCoord').outputs['Object']
    off = N.new('ShaderNodeVectorMath'); off.operation = 'ADD'; L.new(oc, off.inputs[0]); cx = N.new('ShaderNodeCombineXYZ'); L.new(K.mth(N, L, 'MULTIPLY', rnd, 91.), cx.inputs[0]); L.new(K.mth(N, L, 'MULTIPLY', rnd, 47.), cx.inputs[1]); L.new(cx.outputs[0], off.inputs[1]); V = off.outputs[0]
    c = K.ramp(N, L, rnd, [(0, (.026, .023, .021)), (.35, (.048, .041, .035)), (.7, (.074, .062, .050)), (.92, (.108, .088, .067)), (1, (.15, .108, .074))])      # 每片燒出來的深淺不同
    big = K.nz(N, L, .55, 5, .6, None, P); c = K.mix(N, L, 1, c, K.ramp(N, L, big, [(.35, (.74, .74, .75)), (.65, (1.28, 1.22, 1.12))]), 'MULTIPLY')
    f1 = K.nz(N, L, 16, 8, .72, None, V); c = K.mix(N, L, 1, c, K.ramp(N, L, f1, [(.34, (.55, .53, .50)), (.5, (1, 1, 1)), (.68, (1.55, 1.48, 1.36))]), 'MULTIPLY')
    li = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 46, 4, .55, None, V), .60, .66), K.mask(N, L, K.nz(N, L, 1.1, 3, .5, None, P), .46, .60)); c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', li, .7), c, (.21, .205, .165))      # 灰白地衣
    sz = N.new('ShaderNodeSeparateXYZ'); L.new(oc, sz.inputs[0]); low = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, sz.outputs[2], .012, .062))      # 低處（溝裡）
    mn = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, .8, 4, .6, None, P), .62), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 24, 6, .7, None, V), .38)); ms = K.mask(N, L, K.mth(N, L, 'ADD', mn, K.mth(N, L, 'MULTIPLY', low, .085)), .555, .605)
    mc = K.ramp(N, L, K.nz(N, L, 60, 4, .7, None, V), [(.3, (.028, .036, .010)), (.55, (.072, .082, .020)), (.75, (.145, .140, .040))]); c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', ms, .92), c, mc); L.new(c, B.inputs['Base Color'])
    L.new(K.ramp(N, L, ms, [(0, (.74,) * 3), (1, (.96,) * 3)]), B.inputs['Roughness']); B.inputs['Specular IOR Level'].default_value = .32; h = K.bump(N, L, K.nz(N, L, 60, 8, .7, None, V), .55, .003, K.bump(N, L, f1, .5, .006)); L.new(K.bump(N, L, K.mth(N, L, 'MULTIPLY', ms, K.nz(N, L, 90, 3, .6, None, V)), .9, .010, h), B.inputs['Normal'])
    return m


def _proto(nm, tub, seed, end):      # 一片瓦：原點在下緣中央，Y 往上坡，Z 朝外
    r = random.Random(seed); bm = bmesh.new(); nu, nv = 12, 6; W = TW if tub else .235; rise = .086 if tub else .050; th = .017; sw = Vector((seed * 3.1, 1, 2)); L = []
    chip = [0 if r.random() > .45 else r.uniform(.008, .034) for _ in range(3)]; ca = [r.uniform(.1, .9) for _ in range(3)]
    for off in (0, -th):
        for j in range(nv + 1):
            t = j / nv; ring = []
            for i in range(nu + 1):
                u = i / nu; a = math.pi * u; w = W * (1 - .12 * t) * (1 + (off / W * 1.2 if tub else 0)); x = -math.cos(a) * w / 2; z = (math.sin(a) ** (.85 if tub else 1)) * (rise + (off if tub else 0)) * (1 if tub else -1) + (0 if tub else rise + off * .9)
                y = TLEN * t
                if j == 0: y += sum(c * math.exp(-((u - q) / .09) ** 2) for c, q in zip(chip, ca)) + .004 * noise.noise(sw + Vector((u * 5, 0, 0)))      # 缺角
                p = Vector((x, y, z)); p += Vector((0, 0, .0045 * noise.noise(sw + p * 9))); ring.append(bm.verts.new(p))
            L.append(ring)
    A, Bb = L[:nv + 1], L[nv + 1:]
    for j in range(nv):
        for i in range(nu): bm.faces.new((A[j][i], A[j][i + 1], A[j + 1][i + 1], A[j + 1][i])); bm.faces.new((Bb[j + 1][i], Bb[j + 1][i + 1], Bb[j][i + 1], Bb[j][i]))
        for e in (0, nu): bm.faces.new((A[j][e], A[j + 1][e], Bb[j + 1][e], Bb[j][e]))
    for i in range(nu):
        for j in (0, nv): bm.faces.new((A[j][i], A[j][i + 1], Bb[j][i + 1], Bb[j][i]))
    if end and tub:      # 簷口：灰泥塞住的瓦口，縮在裡面一點
        cs = [bm.verts.new((-math.cos(math.pi * i / 10) * W * .44, .022 + .006 * noise.noise(sw + Vector((i, 0, 0))), math.sin(math.pi * i / 10) * (rise - th) * .98)) for i in range(11)]; bm.faces.new(cs)
    if end and not tub:      # 滴水：垂下來的舌片
        top = [bm.verts.new(A[0][i].co + Vector((0, -.003, 0))) for i in range(nu + 1)]; bot = [bm.verts.new(A[0][i].co + Vector((0, -.012, -.045 * math.sin(math.pi * i / nu) ** .7 - .004))) for i in range(nu + 1)]
        for i in range(nu): bm.faces.new((top[i], top[i + 1], bot[i + 1], bot[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(_tile_mat()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(50)); return bpy.data.objects.new(nm, me)


def _protos():
    c = bpy.data.collections.get('QR_Tiles')
    if c: return c
    c = bpy.data.collections.new('QR_Tiles')
    for i in range(8): c.objects.link(_proto(f't{i:02d}', True, i + 1, False))
    for i in range(8, 12): c.objects.link(_proto(f't{i:02d}', False, i + 1, False))
    for i in range(12, 15): c.objects.link(_proto(f't{i:02d}', True, i + 1, True))
    for i in range(15, 17): c.objects.link(_proto(f't{i:02d}', False, i + 1, True))
    return c


def _inst(name, P, coll, MW):      # P＝[(位置, 旋轉矩陣, 大小, 編號)]
    me = bpy.data.meshes.new(name); n = len(P); me.vertices.add(n); me.vertices.foreach_set('co', np.array([p[0][:] for p in P], np.float32).ravel())
    me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array([p[1].to_euler()[:] for p in P], np.float32).ravel()); me.attributes.new('siz', 'FLOAT', 'POINT').data.foreach_set('value', np.array([p[2] for p in P], np.float32)); me.attributes.new('pid', 'INT', 'POINT').data.foreach_set('value', np.array([p[3] for p in P], np.int32))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.matrix_world = MW; g = bpy.data.node_groups.get('QR_TileInst')
    if not g:
        g = bpy.data.node_groups.new('QR_TileInst', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = g.nodes, g.links; gi, go, iop, ci = N.new('NodeGroupInput'), N.new('NodeGroupOutput'), N.new('GeometryNodeInstanceOnPoints'), N.new('GeometryNodeCollectionInfo')
        ci.inputs['Collection'].default_value = coll; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
        def na(nm, t): q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = t; q.inputs['Name'].default_value = nm; return q.outputs['Attribute']
        L.new(gi.outputs[0], iop.inputs['Points']); L.new(ci.outputs[0], iop.inputs['Instance']); iop.inputs['Pick Instance'].default_value = True; e = N.new('FunctionNodeEulerToRotation'); L.new(na('rot', 'FLOAT_VECTOR'), e.inputs[0]); L.new(na('pid', 'INT'), iop.inputs['Instance Index']); L.new(e.outputs[0], iop.inputs['Rotation']); L.new(na('siz', 'FLOAT'), iop.inputs['Scale']); L.new(iop.outputs[0], go.inputs[0])
    o.modifiers.new('GN', 'NODES').node_group = g; return o


def reroof(objs, MW, key, lift=.20, sagk=.10):
    R = random.Random(key); inv = MW.inverted(); objs = [o for o in objs if o.type == 'MESH']; nm = lambda o: o.name.split('.')[0]; loc = lambda o: [inv @ (o.matrix_world @ v.co) for v in o.data.vertices]
    decks = [(nm(o), loc(o), o) for o in objs if nm(o).endswith('_deck') and len(o.data.vertices) == 4]; main = [d for d in decks if '_Roof' in d[0]]
    if not main: print('NO ROOF', key); return
    A = [p for d in main for p in d[1]]; mn = [min(p[i] for p in A) for i in range(3)]; mx = [max(p[i] for p in A) for i in range(3)]; ze, zr = mn[2], mx[2]; tp = sorted(A, key=lambda p: -p.z)[:4]; ax = 0 if max(p.x for p in tp) - min(p.x for p in tp) > max(p.y for p in tp) - min(p.y for p in tp) else 1; HL, HS = (mx[ax] - mn[ax]) / 2, (mx[1 - ax] - mn[1 - ax]) / 2; ca, cs = (mx[ax] + mn[ax]) / 2, (mx[1 - ax] + mn[1 - ax]) / 2
    s3 = key % 97
    def dz(p):      # 整棟上半部一起變形：兩端翹、屋面凹、中段老了微垂
        u, t = (p[ax] - ca) / HL, min(1.1, abs(p[1 - ax] - cs) / HS); w = max(0, min(1, (p.z - (ze - .55)) / .65)); w = w * w * (3 - 2 * w); return w * (lift * min(1.15, abs(u)) ** 3.2 - sagk * math.sin(math.pi * min(1, t)) * (1 if t < 1 else 0) - .035 * (1 - u * u) + .016 * noise.noise(Vector((p.x * .5, p.y * .5, s3))))
    def warp(p): return Vector((p.x, p.y, p.z + dz(p)))
    # 舊瓦、厚屋脊、瓦當全部拿掉
    for o in objs:
        n = nm(o); tl = any(m and m.name.startswith('QX_TileScan') for m in o.data.materials)
        if tl and (n.endswith(('_pan', '_tube')) or n in ('Cylinder',) or any(k in n for k in ('_Drip', 'VergeTile', 'RidgeStack', 'RidgeCap', 'RidgeTiles', 'RidgeHorn'))): o.hide_render = True; o.hide_viewport = True
        elif tl and 'RidgeBase' in n: o.data.materials.clear(); o.data.materials.append(_tile_mat())
    # 牆、樑、板：切細後跟著變形
    for o in objs:
        if o.hide_render: continue
        bb = [inv @ o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.z for p in bb) < ze - .55: continue
        if o.data.users > 1: o.data = o.data.copy()
        M = inv @ o.matrix_world; Mi = M.inverted(); span = max(max(p[i] for p in bb) - min(p[i] for p in bb) for i in (0, 1)); nv = len(o.data.vertices)
        if span < .5 and nv > 8 or span < .35:      # 小東西整個移動，不變形
            c = sum(bb, Vector()) / 8; o.matrix_world = MW @ Matrix.Translation((0, 0, dz(c))) @ M; continue
        if nv < 700:
            bm = bmesh.new(); bm.from_mesh(o.data)
            for _ in range(5):
                lg = [e for e in bm.edges if ((M @ e.verts[0].co) - (M @ e.verts[1].co)).length > .55 and max((M @ v.co).z for v in e.verts) > ze - .6]
                if not lg: break
                bmesh.ops.subdivide_edges(bm, edges=lg, cuts=1, use_grid_fill=True)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free()
        for v in o.data.vertices: p = M @ v.co; v.co = Mi @ warp(p)
        o.data.update()
    # 鋪瓦
    I = []
    for n, Q, o in decks:
        Q = sorted(Q, key=lambda p: -p.z); T, Bt = Q[:2], Q[2:]; mT, mB = (T[0] + T[1]) / 2, (Bt[0] + Bt[1]) / 2; u = (T[1] - T[0]).normalized(); dn = mB - mT; dn -= u * dn.dot(u); SL = dn.length; dn.normalize(); nr = u.cross(dn)
        if nr.z < 0: nr = -nr; u = -u
        LN = (T[1] - T[0]).length; ism = '_Roof' in n; nc = max(2, round(LN / PIT)); pt = LN / nc; nrw = int((SL + .05) / EXPO) + (1 if ism else 0)
        for r in range(nrw + 1):
            s = SL + .07 - r * EXPO
            if s < (.0 if ism else .12): break
            for c in range(nc + 1):
                for tub in (False, True):
                    if not tub and c == nc: continue
                    if r > 0 and tub and R.random() < .0012: continue
                    x = -LN / 2 + (c + (0 if tub else .5)) * pt
                    if tub and c in (0, nc): x -= math.copysign(.07, x)
                    x += R.gauss(0, .0055); sj = s + R.gauss(0, .009); hz = (.085 if tub else .022) + R.uniform(-.004, .004); base = mT + u * x + dn * sj; e = .04; p0 = warp(base); pu = warp(base - dn * .2); px = warp(base + u * .2); Y = (pu - p0).normalized(); X = px - p0; X = (X - Y * X.dot(Y)).normalized(); Z = X.cross(Y)
                    if Z.z < 0: X = -X; Z = -Z
                    M3 = Matrix((X, Y, Z)).transposed() @ Matrix.Rotation(-.075 + R.gauss(0, .012), 3, 'X') @ Matrix.Rotation(R.gauss(0, .028), 3, 'Z') @ Matrix.Rotation(R.gauss(0, .03), 3, 'Y'); pid = (R.randrange(12, 15) if tub else R.randrange(15, 17)) if r == 0 else (R.randrange(8) if tub else R.randrange(8, 12)); I.append((p0 + Z * (hz + .024), M3, R.uniform(.97, 1.04) * pt / PIT, pid))
    # 屋脊：兩側斜扣一排、上面疊兩排，兩端往上翹
    zt = zr + .10; ea = Vector((1, 0, 0)) if ax == 0 else Vector((0, 1, 0)); es = Vector((0, 1, 0)) if ax == 0 else Vector((1, 0, 0)); cc = ea * ca + es * cs
    for lay, (sd, h, sc_, tilt, ln) in enumerate([(-.125, .035, 1.15, -.55, 1.), (.125, .035, 1.15, .55, 1.), (0, .115, 1.15, 0, 1.0), (0, .205, 1.0, 0, .985)]):
        st = .205 * sc_; n = int(2 * HL * ln / st)
        for k in range(n + 1):
            for hf in (0,):
                a = -HL * ln + (k + .5) * 2 * HL * ln / (n + 1); sg = 1 if a < 0 else -1; b = cc + ea * a + es * sd + Vector((0, 0, zt + h)); ex = lambda q: Vector((0, 0, .16 * max(0, (abs((q - cc).dot(ea)) - HL * .80) / (HL * .20)) ** 2.0)); p0 = warp(b) + ex(b); q = b + ea * sg * .15; p1 = warp(q) + ex(q); Y = (p1 - p0).normalized(); X = Y.cross(Vector((0, 0, 1))).normalized(); Z = X.cross(Y)
                M3 = Matrix((X, Y, Z)).transposed() @ Matrix.Rotation((tilt * (1 if (es.dot(X) > 0) else -1)) + R.gauss(0, .03), 3, 'Y') @ Matrix.Rotation(-.06 + R.gauss(0, .015), 3, 'X') @ Matrix.Rotation(R.gauss(0, .03), 3, 'Z'); I.append((p0 - Y * .12 + Z * R.uniform(-.005, .005), M3, sc_, R.randrange(8)))
    return _inst(f'QR_Roof_{key}', I, _protos(), MW)
