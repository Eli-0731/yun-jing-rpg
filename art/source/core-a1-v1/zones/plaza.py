# 12/17 廣場：清掉誤顯示的舊零件、樹根青苔、樹台植物、台腳野草。由 village_zones.py 的 plaza2 旗標執行（接在 lawns 之後）
import random as _r, numpy as np
from mathutils import noise
from mathutils.bvhtree import BVHTree
P_ = _r.Random(1222); kl = [o for o in bpy.data.objects if o.name.startswith('ZONE_EAST_TH_') and bpy.data.objects.get(o.name[13:]) and (bpy.data.objects[o.name[13:]].hide_render or bpy.data.objects[o.name[13:]].hide_viewport)]
n0 = len(kl); [bpy.data.objects.remove(o, do_unlink=True) for o in kl]; print('PLZ stray removed', n0, flush=True)
# ---------- 樹根青苔：朝上的面、離地 4.5 m 以下、一塊一塊 ----------
m = bpy.data.materials['GodTreeBark']; N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); s = B.inputs['Base Color'].links[0].from_socket
ge = N.new('ShaderNodeNewGeometry'); sp, sn = N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], sp.inputs[0]); L.new(ge.outputs['Normal'], sn.inputs[0])
def mr(src, a, b, c=0., d=1.): q = N.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs['From Min'].default_value, q.inputs['From Max'].default_value, q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = a, b, c, d; L.new(src, q.inputs['Value']); return q.outputs[0]
def mul(a, b): q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; L.new(a, q.inputs[0]); L.new(b, q.inputs[1]); return q.outputs[0]
def nz(sc_, det): q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc_; q.inputs['Detail'].default_value = det; L.new(ge.outputs['Position'], q.inputs['Vector']); return q.outputs[0]
fac = mul(mul(mr(sn.outputs['Z'], .05, .65), mr(sp.outputs['Z'], 2.2, 5.5, 1, 0)), mul(mr(nz(.9, 5), .40, .60), mr(nz(16, 4), .30, .62, .35, .95)))
mc = N.new('ShaderNodeMix'); mc.data_type = 'RGBA'; ca = [q for q in mc.inputs if q.type == 'RGBA']; L.new(nz(7, 3), next(q for q in mc.inputs if q.type == 'VALUE')); ca[0].default_value, ca[1].default_value = (.035, .050, .012, 1), (.095, .112, .030, 1)
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; cb = [q for q in mx.inputs if q.type == 'RGBA']; L.new(fac, next(q for q in mx.inputs if q.type == 'VALUE')); L.new(s, cb[0]); L.new(next(q for q in mc.outputs if q.type == 'RGBA'), cb[1]); L.new(next(q for q in mx.outputs if q.type == 'RGBA'), B.inputs['Base Color'])
# ---------- 樹台上下的植物 ----------
Vs, Ts, Ob, v0, f0 = [], [], [], 0, 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or not o.data.polygons or not o.name.startswith(('PZ01', 'PZ02', 'Root', 'Core', 'Fib', 'Strand', 'PZ_Paving')): continue
    me = o.data; k = len(me.vertices); co = np.empty(k * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world); Vs.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); Ts.append(t.reshape(-1, 3) + v0); v0 += k; f0 += len(Ts[-1]); Ob.append((f0, o.name))
BV = BVHTree.FromPolygons(np.concatenate(Vs).tolist(), np.concatenate(Ts).tolist()); Fi = np.array([q[0] for q in Ob]); print('PLZ bvh', f0, len(Ob), flush=True)
PR = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); LOW, MID, TALL = [PR[i] for i in (0, 1, 2, 3, 4, 5, 14, 17)], [PR[i] for i in (6, 7, 8, 9, 10, 20)], [PR[i] for i in (11, 12, 13, 19, 21)]
def lib(path, pref):
    with bpy.data.libraries.load(path, link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith(pref)]
    G_ = {}
    for o in d_.objects:
        if o is not None and o.type == 'MESH' and o.parent: G_.setdefault(o.parent.name.split('.')[0], []).append((o.data, o.matrix_basis.copy()))
    return G_
FL = lib(ZD + 'ZN10_Flowers_v002.blend', 'QP01'); KS = [k for k in sorted(FL) if 'YellowBush' not in k]; np_ = 0; cn = {'top': 0, 'root': 0, 'foot': 0}
def put(ms, p, s):
    global np_
    Mx = Matrix.Translation(p) @ Matrix.Rotation(P_.uniform(0, 6.283), 4, 'Z') @ Matrix.Scale(s, 4)
    for me, mw in ms: o = bpy.data.objects.new('ZONE_PLZ_%05d' % np_, me); sc.collection.objects.link(o); o.matrix_world = Mx @ mw; np_ += 1
one = lambda o: [(o.data, Matrix.Identity(4))]
def steps(x, y): return abs(x) < (3.7 if y < 0 else 2.8) and abs(y) > 8.2
for _ in range(5200):
    a, r = P_.uniform(0, 6.283), 9.45 * P_.uniform(.12, 1) ** .5; x, y = math.cos(a) * r, math.sin(a) * r
    if steps(x, y): continue
    l, n, i, _d = BV.ray_cast(Vector((x, y, 4.2)), Vector((0, 0, -1)), 6)
    if l is None: continue
    nm = Ob[int(np.searchsorted(Fi, i, side='right'))][1]; v_ = noise.noise(Vector((x * .7, y * .7, 2)))
    if nm.startswith('PZ01_Top'):
        rim = r > 8.6
        if P_.random() > .34 + v_ * .9 + (.25 if rim else 0): continue
        if P_.random() < .10 + max(0, v_) * .25: put(FL[KS[int((noise.noise(Vector((x * .35, y * .35, 8))) * .5 + .5) * 2.4 * len(KS)) % len(KS)]], l - Vector((0, 0, .01)), P_.uniform(.45, .8))
        else: put(one(P_.choice(TALL if P_.random() < .3 + v_ * .5 else MID)), l - Vector((0, 0, .01)), P_.uniform(.8, 1.5))
        cn['top'] += 1
    elif nm.startswith(('Root', 'Fib', 'Strand')) and n.z > .72 and l.z < 2.4 and v_ > .02 and P_.random() < .6: put(one(P_.choice(LOW if P_.random() < .75 else MID)), l - Vector((0, 0, .015)), P_.uniform(.45, .85)); cn['root'] += 1
for _ in range(1500):      # 台腳：牆和石板的交界
    a = P_.uniform(0, 6.283); r = 10.02 + abs(P_.gauss(0, .16)); x, y = math.cos(a) * r, math.sin(a) * r; v_ = noise.noise(Vector((x * .6, y * .6, 5)))
    if steps(x, y) or P_.random() > .42 + v_ * 1.3: continue
    l, n, i, _d = BV.ray_cast(Vector((x, y, .75)), Vector((0, 0, -1)), 2)
    if l is None or l.z > .16: continue
    if P_.random() < .08 + max(0, v_) * .3: put(FL[P_.choice([k for k in KS if k.endswith('_S')])], l, P_.uniform(.5, .85))
    else: put(one(P_.choice(TALL if P_.random() < .35 else MID)), l - Vector((0, 0, .01)), P_.uniform(.8, 1.4))
    cn['foot'] += 1
print('PLZ plants', cn, np_, 'DONE', flush=True)
