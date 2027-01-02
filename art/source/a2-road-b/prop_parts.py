"""prop_parts.py：A2 官道酒罈堆、客棧共用零件——布、線頭、泥封、荷葉；還有遠景減面和烘焙輸出（deliver）。單位公尺。"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
import tool_parts as T
import bamboo_parts as BP
from qy_common import K
V, fb, sm = P.V, K.fb, P.sm; PI = math.pi


def stub(name, col, rough=.8, metal=0.):
    """灰模階段的平塗材質：只分得出木、石、陶、布、鐵。每片（屬性 tv）深淺差一點、縫裡暗一點，看得出分件。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); B.inputs['Roughness'].default_value = rough; B.inputs['Metallic'].default_value = metal
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'; mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .78; mr.inputs['To Max'].default_value = 1.18; L.new(at.outputs['Fac'], mr.inputs['Value'])
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = .07; ma = N.new('ShaderNodeMapRange'); ma.inputs['From Min'].default_value = .25; ma.inputs['From Max'].default_value = .85; ma.inputs['To Min'].default_value = .32; L.new(ao.outputs['AO'], ma.inputs['Value'])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(mr.outputs[0], mu.inputs[0]); L.new(ma.outputs[0], mu.inputs[1]); vs = N.new('ShaderNodeVectorMath'); vs.operation = 'SCALE'; vs.inputs[0].default_value = col; L.new(mu.outputs[0], vs.inputs['Scale']); L.new(vs.outputs[0], B.inputs['Base Color']); return m


def sheet(name, S, nu, nv, th, mat, keep=None, wrap=False, tv=.5):
    """一塊布：S(u, v)→點（u、v∈0–1）；keep(u, v) 為假的格子剪掉（破口、撕爛的下緣）；wrap＝u 方向首尾相接。給厚度，兩面都有。"""
    b = bmesh.new(); tl, ul, vl = (b.verts.layers.float.new(k) for k in ('tv', 'cu', 'cv_')); G = {}; n = nu if wrap else nu + 1
    for i in range(n):
        for j in range(nv + 1): q = b.verts.new(S(i / nu, j / nv)); q[tl] = tv; q[ul] = i / nu; q[vl] = j / nv; G[i, j] = q
    for i in range(nu):
        for j in range(nv):
            if keep and not keep((i + .5) / nu, (j + .5) / nv): continue
            f = b.faces.new((G[i, j], G[(i + 1) % n, j], G[(i + 1) % n, j + 1], G[i, j + 1])); f.smooth = True
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS'); me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    md = o.modifiers.new('th', 'SOLIDIFY'); md.thickness = th; md.offset = 0; md.use_even_offset = False; return o


def threads(name, pts, mat, seed=1, l=(.006, .022), per=2, r=.0006, down=1., out=None):
    """布邊脫出來的線頭：pts＝[(點, 往外的方向)…]。"""
    rr = random.Random(seed); it = []
    for p, d in pts:
        for _ in range(per):
            L = rr.uniform(*l) * (2.2 if rr.random() < .06 else 1); e = (Vector(d) + V(rr.gauss(0, .35), rr.gauss(0, .35), rr.gauss(0, .15) - .4 * down)).normalized(); q = Vector(p) + V(rr.uniform(-.004, .004), 0, rr.uniform(-.001, .001)); m = q + e * L * .5 + V(rr.gauss(0, .001), rr.gauss(0, .001), 0); it += [(q, m, r), (m, m + (e + V(rr.gauss(0, .5), rr.gauss(0, .5), -.6 * down)).normalized() * L * .5, r * .8)]
    return P.straws(name, it, mat)


def cap_mud(name, c, R, h, mat, seed, n=48):
    """黃泥封口：手拍的圓餅，邊緣圓、頂上微凹，有指印。"""
    rr = random.Random(seed); sd = rr.uniform(0, 50); g = P.G().layers('tv'); rg = []; pf = [(.80, .0), (.95, .10), (1., .32), (.985, .55), (.90, .78), (.74, .92), (.52, .985), (.26, 1.), (.06, .99)]
    for r, z in pf:
        rg.append([g.v(V(c[0] + R * r * math.cos(a) * (1 + .055 * fb(V(math.cos(a) * 1.6, math.sin(a) * 1.6, sd), 1, 2) + .055 * fb(V(math.cos(a) * 4.5, math.sin(a) * 4.5, sd + z * 2), 1, 2)), c[1] + R * r * math.sin(a) * (1 + .055 * fb(V(math.cos(a) * 1.6, math.sin(a) * 1.6, sd), 1, 2) + .055 * fb(V(math.cos(a) * 4.5, math.sin(a) * 4.5, sd + z * 2), 1, 2)), c[2] + h * z * (1 + .10 * fb(V(math.cos(a) * r * 1.6 + sd, math.sin(a) * r * 1.6, 3), 1, 2)) + h * .10 * fb(V(math.cos(a) * r * 5, math.sin(a) * r * 5, sd), 1, 3) * (r > .2)), tv=.5) for a in (math.tau * k / n for k in range(n))])
    g.loft(rg); g.f(*rg[-1]); return g.obj(name, mat)


def leaf_skirt(name, c, r0, r1, dz, mat, seed, layers=2, n=132, m=10, body=None):
    """蓋在罈口的乾葉子：從繩子底下往外攤、往下垂，一片一片有葉脈的凸稜，邊緣撕成尖角。body(z)＝罈身半徑，葉子不會鑽進罈子裡。"""
    out = []; rr = random.Random(seed)
    for q in range(layers):
        nl = rr.choice((8, 9, 10)); ph = rr.uniform(0, 6.3); sd = rr.uniform(0, 60); ln = [rr.uniform(.72, 1.12) for _ in range(nl)]
        def S(u, v, q=q, nl=nl, ph=ph, sd=sd, ln=ln):
            a = math.tau * u; w = (a + ph) / math.tau * nl; k = int(math.floor(w)) % nl; f = (w % 1) * 2 - 1                                                # f＝在這片葉子裡的左右 −1…1
            lob = 1 - .42 * abs(f) ** 2.4 + .10 * abs(math.sin(f * PI * 2.5)) * (1 - abs(f)) - .06 + .10 * fb(V(f * 5, k * 3.1, sd), 1, 2); L = ln[k] * lob; t = v * L; r = r0 + (r1 - r0) * t ** .82; z = c[2] - dz * t ** 1.55 + .0045 * q * (1 - v)
            r += .004 + .0055 * q + .010 * v * (math.cos(f * PI) * .5 + .5) + .026 * v ** 2 * fb(V(f * 3, k * 2.3, sd + 5), 1, 2) + .010 * v ** 3 - .006 * v * (abs(f) > .9)
            z += .010 * v * fb(V(f * 2, k * 2, sd), 1, 2) + .016 * v ** 3 * fb(V(k * 1.7, sd, 2), 1, 2)
            if body: r = max(r, body(z) + .004 + .004 * q)
            return V(c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)
        out.append(sheet(name, S, n, m, .0022, mat, wrap=True, tv=rr.random()))
    return out


# ---------- 遠景模型 ----------
LODK = ((('Fray', 'Fringe'), .5, 0), (('Stitch', 'Miter', 'Knot', 'TailF', 'CoilTie', 'Hook', 'Stud', 'Keeper', 'Buckle', 'Rivet', 'Welt', 'Wrap', 'ForkTie'), .7, 0), (('Fret',), 1, 0), (('Peg',), 1, .5), (('Leaf',), .62, .24), (('Jar', 'Empty', 'Small', 'Foot', 'Mud'), .60, .26), (('Tail',), .6, .25),
        (('Tie', 'Rope', 'Waist', 'Coil', 'Rein', 'Link', 'Ring', 'Eye', 'Stirrup', 'Tine'), .60, .28), (('Cloth', 'Blanket', 'Sack', 'Patch', 'Curtain'), .5, .17), (('',), .5, .20))
def tag_parts(objs):
    """每個零件記下是哪一種（頂點屬性 cid），合併以後遠景還分得出來。回傳種類名單。"""
    N = sorted({o.name.split('.')[0] for o in objs})                                   # 編號照名字排；只重烘其中一組時，新零件的名字要排在最後（小寫開頭），不然別組的編號會錯位
    for o in objs: Q.set_attr(o, 'cid', [float(N.index(o.name.split('.')[0]))] * len(o.data.vertices))
    return N
def lod_by_part(o, k, names, own=None):
    """遠景模型照零件分別減面：罈子、布、葉子各減各的，線頭和小鐵件到最遠那級整個拿掉。全部混在一起減，會把罈子吃塌、把葉子變成尖刺。k=1 時貼圖接縫上的點不動。"""
    me = o.data; n = len(me.vertices); a = np.empty(n, np.float32); me.attributes['cid'].data.foreach_get('value', a); a = np.rint(a).astype(int); t0 = Q.tris(o); out = []
    for c in np.unique(a):
        nm = names[c]; r = (own or {}).get(nm, next(q[1:] for q in LODK if any(w in nm.split('_', 1)[-1] for w in q[0])))[k - 1]
        if r <= 0: continue
        p = o.copy(); p.data = me.copy(); bpy.context.scene.collection.objects.link(p); b = bmesh.new(); b.from_mesh(p.data); L = b.verts.layers.float['cid']; bmesh.ops.delete(b, geom=[v for v in b.verts if round(v[L]) != c], context='VERTS'); lock = set()
        if k == 1 and r < 1:
            ul = b.loops.layers.uv.active; b.verts.index_update()
            for v in b.verts:
                q = [l[ul].uv for l in v.link_loops]
                if any((x - q[0]).length > 2e-4 for x in q[1:]): lock.add(v.index)
        b.to_mesh(p.data); b.free(); m = len(p.data.vertices)
        if len(lock) > .55 * m: lock = set()                                            # 接縫太多，鎖了減不下來
        if r < 1:
            md = p.modifiers.new('dec', 'DECIMATE'); md.ratio = r; md.use_collapse_triangulate = True
            if lock: g = p.vertex_groups.new(name='fr'); g.add([i for i in range(m) if i not in lock], 1., 'REPLACE'); md.vertex_group = 'fr'
            Q.sel([p]); bpy.ops.object.modifier_apply(modifier='dec')
            if lock: p.vertex_groups.remove(p.vertex_groups['fr'])
        out.append(p)
    j = Q.join(out, o.name + '_t') if len(out) > 1 else out[0]; old = o.data; o.data = j.data; bpy.data.objects.remove(j); bpy.data.meshes.remove(old); print('LOD PART', k, t0, '→', Q.tris(o), flush=True)


# ---------- 減面、烘焙、輸出（道具和客棧共用） ----------
def thin(o, RD, rr):
    """近景模型減面。一根一根的線頭不塌陷（會變碎片），改成整根抽掉一部分。"""
    k = o.name.split('.')[0]; r = RD.get(k, RD['*'])
    if r >= 1: return
    if 'Fray' not in k and 'Fringe' not in k: Q.decimate(o, r); return
    b = bmesh.new(); b.from_mesh(o.data); seen, kill = set(), []
    for v in b.verts:
        if v in seen: continue
        st, c = [v], [v]; seen.add(v)
        while st:
            for e in st.pop().link_edges:
                for u in e.verts:
                    if u not in seen: seen.add(u); st.append(u); c.append(u)
        if rr.random() > r: kill += c
    bmesh.ops.delete(b, geom=kill, context='VERTS'); b.to_mesh(o.data); b.free()
def deliver(SID, VER, PARTS, GRP, RD, info, COL, SOCK, OFF, size, metal=(), own=None, ctol=.08, tol=.03, shift=(0, 0, 0)):
    """GRP＝[(貼圖組, (零件類…), 尺寸)]，RD＝{零件名: 近景留多少}。only=組名 只烘一組；parts 讀回各組再合併（見 kit/qy_common.run_build）。"""
    AV, arg = Q.AV, Q.arg; ALL = sum(PARTS.values(), []); tx = int(arg('tex', 0)); GR = [(n, sum((PARTS[k] for k in ks), []), tx or t) for n, ks, t in GRP]; Q.apply_mods(ALL); CN = tag_parts(ALL); rr = random.Random(5)
    if 'parts' not in AV:
        for o in ALL: thin(o, RD, rr)
        P.cull_hidden(ALL, rays=110, only=[o for o in (next(v for n, v, t in GR if n == arg('only')) if arg('only') else ALL) if 'Keep' not in o.name]); print('GD LOW', SID, {n: sum(Q.tris(o) for o in v) for n, v, t in GR}, flush=True)
    for o in ALL:                                                                       # GUV＝照木紋／罈身貼照片底圖用的座標，烘完就拿掉；UVMap＝遊戲用的不重疊座標
        u = o.data.uv_layers; u.get('GUV') or u.new(name='GUV'); w = u.get('UVMap') or u.new(name='UVMap'); u.active = w; w.active_render = True
    def clean(g):
        for o in g.values():
            o.location = o.location + V(*shift)                                         # 整件挪到原點＝外框底部中心（只在合併前挪，烘焙不用重來）
            if o.data.uv_layers.get('GUV'): o.data.uv_layers.remove(o.data.uv_layers['GUV'])
    T2 = lambda p: V(*p) + V(*OFF) + V(*shift); bx = lambda a, b: (tuple(min(p, q) for p, q in zip(a, b)), tuple(max(p, q) for p, q in zip(a, b)))
    d, Lo, cl = Q.run_build(SID, VER, GR, 2048, info, [bx(T2(a), T2(b)) for a, b in COL], [(n, tuple(T2(p))) for n, p in SOCK], ratios=((1, .98), (2, .98)), lod_pre=lambda o, k: lod_by_part(o, k, CN, own), each_uv=.6, post=clean, metal=metal)
    Q.validate(d, SID, VER, {'size': tuple(round(float(v), 3) for v in size), 'materials': len(GR), 'ctol': ctol, 'tol': tol})
