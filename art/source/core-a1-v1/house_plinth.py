# ---- 12/06 石牆腳（核心組）：照設計圖 H3——白牆下一圈亂石牆基，大小不一、圓鈍、錯縫、石縫塞小石、縫裡深色灰泥；
#      村子裡照每面牆前的地面高度墊高（露出約 0.7 m），不會被土埋掉；碰到門窗就壓低 ----
#   plinth(objs, MW, key, gzf=None)：objs＝一棟房子的物件，MW＝房子本地→世界，gzf(x, y)＝世界座標地面高度（沒有就當 0）
#   單獨測：blender -b --factory-startup -P house_day.py -- gen2/H10.blend out plinth
import bpy, bmesh, math, random, sys
import numpy as np
from mathutils import Vector, Matrix, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
PL_SHOW, PL_MIN, PL_MAX = .72, .62, 1.15
PL_LOW = {9: .28}      # 12/06 設計圖牆腳只露一點碎石的房子（Josh 那 16 棟照設計圖）：key → 露出高度      # 地面以上露出多高；本地高度下限、上限


def _pl_mats():
    s = bpy.data.materials.get('QP_Rubble')
    if not s:
        s = K.stone('QP_Rubble', speck=.12, moss=.45, streak=.35)
        N, L = s.node_tree.nodes, s.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); src = B.inputs['Base Color'].links[0].from_socket
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'      # 每顆石頭深淺、冷暖不同
        L.new(K.mix(N, L, 1, src, K.ramp(N, L, at.outputs['Fac'], [(0, (.62, .60, .58)), (.35, (.86, .82, .76)), (.7, (1.02, .97, .88)), (1, (1.12, 1.02, .86))]), 'MULTIPLY'), B.inputs['Base Color'])
    m = bpy.data.materials.get('QP_Mortar')
    if not m:
        m = bpy.data.materials.new('QP_Mortar'); N, L, B = K.nodes(m)
        c = K.ramp(N, L, K.nz(N, L, 9, 8, .7), [(.3, (.022, .020, .016)), (.7, (.055, .048, .037))]); L.new(c, B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = .97; L.new(K.bump(N, L, K.nz(N, L, 40, 6, .7), .8, .01), B.inputs['Normal'])
    return s, m


_PT = None
def _sphere():
    global _PT
    if _PT is None:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        _PT = (np.array([v.co[:] for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]); bm.free()
    return _PT


def plinth(objs, MW, key, gzf=None):
    feet = [o for o in objs if o.type == 'MESH' and '_Foot' in o.name]
    if not feet: return None
    rr = random.Random(key * 131 + 7); Mi = MW.inverted(); SV, SF = _sphere()
    def lbb(o):
        p = [Mi @ o.matrix_world @ Vector(c) for c in o.bound_box]; return Vector([min(q[i] for q in p) for i in range(3)]), Vector([max(q[i] for q in p) for i in range(3)])
    skip = ('_Foot', '_Front', '_Back', 'Gable', 'Plaster', 'Roof', 'Step', 'deck', 'Ridge', 'Eave', 'Rafter', 'Beam')
    soft = ('Vine', 'Leaf', 'Flower', 'Stem', 'Shelf', 'Pot', 'Stall', 'Rack', 'Jar', 'Bsk', 'Basket', 'Sieve', 'Planter', 'Bush', 'Post')   # 12/07 爬藤、架子、盆罐不是牆上開口，不能把石牆腳壓低（背牆黑縫的原因）
    obs = [lbb(o) for o in objs if o.type == 'MESH' and not any(k in o.name for k in skip + soft)]
    hc = sum((sum(lbb(f), Vector()) / 2 for f in feet), Vector()) / len(feet)
    V, Fc, TV, MI = [], [], [], []
    def put(pts, faces, tv, mi):
        b = len(V); V.extend(pts); Fc.extend([[b + i for i in f] for f in faces]); TV.extend([tv] * len(pts)); MI.extend([mi] * len(faces))
    for f in feet:
        a, b = lbb(f); ax = 0 if b.x - a.x > b.y - a.y else 1; nx = 1 - ax      # ax＝沿牆方向，nx＝牆的法線方向
        s = 1 if (a[nx] + b[nx]) / 2 > hc[nx] else -1; plane = b[nx] if s > 0 else a[nx]
        u0, u1 = a[ax], b[ax]
        def loc(u, w, z):      # 牆面座標（沿牆 u、往外 w、高 z）→ 房子本地
            p = [0, 0, z]; p[ax] = u; p[nx] = plane + s * w; return p
        gl = []
        for i in range(int((u1 - u0) / .4) + 2):
            u = min(u1, u0 + i * .4); pw = MW @ Vector(loc(u, .25, 0)); gl.append((Mi @ Vector((pw.x, pw.y, gzf(pw.x, pw.y)))).z if gzf else 0.)
        _lo = PL_LOW.get(key); ztop = max(max(gl) + _lo, b.z + .04) if _lo else min(PL_MAX, max(PL_MIN, max(gl) + PL_SHOW)); z0 = min(min(gl) - .18, a.z)
        ob = [(q[0][ax], q[1][ax], q[0].z) for q in obs if q[1][ax] - q[0][ax] < 3.6 and .25 < q[0].z < 2.2 and (q[1][nx] - plane) * s > -.45 and (q[0][nx] - plane) * s < .40]
        def lim(c, d):
            return min([ztop] + [bz - .03 for oa, obb, bz in ob if oa < d - .02 and obb > c + .02])
        rows, z = [], z0
        while z < ztop - .06:
            rh = rr.uniform(.16, .31)
            if ztop - (z + rh) < .13: rh = ztop - z
            rows.append((z, rh)); z += rh
        for z, rh in rows:
            u = u0 - rr.uniform(0, .25)
            while u < u1 - .04:
                ln = rr.uniform(.24, .66) * (rh / .24) ** .4; c, d = max(u0 - .02, u), min(u1 + .02, u + ln); u += ln
                if d - c < .07: continue
                top = lim(c, d); hh = min(rh, top - z)
                if hh < .07: continue
                # 灰泥底：每格後面一片深色
                q = [loc(c, -.10, z), loc(d, -.10, z), loc(d, -.10, z + hh - .02), loc(c, -.10, z + hh - .02), loc(c, -.07, z), loc(d, -.07, z), loc(d, -.07, z + hh - .02), loc(c, -.07, z + hh - .02)]
                put(q, [[0, 1, 2, 3], [4, 7, 6, 5], [3, 2, 6, 7], [0, 4, 5, 1], [0, 3, 7, 4], [1, 5, 6, 2]], .5, 1)
                # 石頭：超橢圓（圓鈍的方）、鼓起、表面起伏、前面稍平、在牆面內微微傾斜
                L_, H_ = (d - c) - rr.uniform(.02, .05), hh * (rr.uniform(.93, 1.0) if z + rh >= ztop - .01 else rr.uniform(.80, .97)); D_ = rr.uniform(.16, .26); e = rr.uniform(2.4, 3.6); fl = rr.uniform(.6, .85)
                sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), rr.uniform(0, 99))); tl = rr.uniform(-.09, .09); ct, st = math.cos(tl), math.sin(tl)
                uc, zc, wc = (c + d) / 2 + rr.uniform(-.01, .01), z + hh / 2 + rr.uniform(-.015, .015), rr.uniform(-.005, .045) - D_ / 2 + .04
                pts = []
                for p in SV:
                    qn = (abs(p[0]) ** e + abs(p[1]) ** e + abs(p[2]) ** e) ** (1 / e); x, y, zz = p / qn; pv = Vector((x, y, zz))
                    k = 1 + .07 * noise.noise(pv * 1.1 + sd) + .025 * noise.noise(pv * 4.5 + sd)
                    x, y, zz = x * k, y * k * (fl if y > 0 else 1), zz * k
                    du, dz = x * L_ / 2, zz * H_ / 2; du, dz = du * ct - dz * st, du * st + dz * ct
                    pts.append(loc(uc + du, wc + y * D_ / 2, zc + dz))
                put(pts, SF, rr.random(), 0)
                # 石縫塞小石（約三成的縫）
                if rr.random() < .32 and z + rh < top - .03:
                    r_ = rr.uniform(.035, .06); uc2 = d - .01; sd2 = sd + Vector((5, 5, 5)); pts = []
                    for p in SV:
                        pv = Vector(p); k = r_ * (1 + .2 * noise.noise(pv * 1.3 + sd2)); pts.append(loc(uc2 + p[0] * k * 1.4, -.01 + p[1] * k, z + rh + p[2] * k * .8))
                    put(pts, SF, rr.random() * .6, 0)
        f.hide_render = True; f.hide_viewport = True
    me = bpy.data.meshes.new(f'QP_Plinth_{key}'); me.from_pydata([Vector(p) for p in V], [], Fc)
    sm, mm = _pl_mats(); me.materials.append(sm); me.materials.append(mm); me.polygons.foreach_set('material_index', MI)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); at = me.attributes.new('tv', 'FLOAT', 'POINT'); at.data.foreach_set('value', TV)
    o = bpy.data.objects.new(f'QP_Plinth_{key}', me); o.matrix_world = MW; (feet[0].users_collection[0] if feet[0].users_collection else bpy.context.scene.collection).objects.link(o)
    print('PLINTH', key, len(V), flush=True); return o
