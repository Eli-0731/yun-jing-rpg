# ---- 12/05 市集（核心組）：攤子的竹、木、布做舊；米袋換成真的麻袋；桌上、橫桿、地上補滿貨（陶罐、麻袋、竹籃、布料）。接在 village_polish.py 後面 ----
import json
MK = random.Random(815); _mt0 = time.time(); DIM = json.load(open(_A1 + 'team-assets/dims.json')); VB_ = 'village-houses-b/'
if 'place_asset' not in globals():
    import os
    A1 = _A1; exec(open(_A1 + 'village_team_assets.py', encoding='utf-8').read().split('\n    return root')[0] + '\n    return root\n')
for o in list(bpy.data.objects):
    if o.name.startswith('MKT_') : bpy.data.objects.remove(o)


def weave(N, L, B, oc, s=1050, amt=.55):      # 看得到經緯線的粗布
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(oc, sp.inputs[0]); w = K.nz(N, L, 9, 3, .5, None, oc); a = K.mth(N, L, 'SINE', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'ADD', sp.outputs[0], sp.outputs[1]), s), K.mth(N, L, 'MULTIPLY', w, 9))); b = K.mth(N, L, 'SINE', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'ADD', sp.outputs[2], K.mth(N, L, 'MULTIPLY', sp.outputs[1], .7)), s), K.mth(N, L, 'MULTIPLY', w, 7)))
    return K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'ADD', a, b), .5)


def redo(m, tint, kind):      # 在原來的顏色上做舊：壓暗、水漬、髒邊、布紋
    if m.get('old2'): return
    m['old2'] = 1; N, L = m.node_tree.nodes, m.node_tree.links; B = next(q for q in N if q.type == 'BSDF_PRINCIPLED'); ip = B.inputs['Base Color']; oc = N.new('ShaderNodeTexCoord').outputs['Object']; src = ip.links[0].from_socket if ip.is_linked else tuple(ip.default_value)[:3]; nrm = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].is_linked else None
    c = K.mix(N, L, 1, src, tint, 'MULTIPLY'); st = K.nz(N, L, 2.4 if kind != 'cloth' else 1.9, 8, .68, None, oc); c = K.mix(N, L, 1, c, K.ramp(N, L, st, [(.34, (.48, .42, .35)), (.48, (.95, .93, .90)), (.70, (1.18, 1.15, 1.10))]), 'MULTIPLY'); B.inputs['Roughness'].default_value = .93 if kind == 'cloth' else .72; B.inputs['Specular IOR Level'].default_value = .18 if kind == 'cloth' else .35
    if kind == 'cloth':
        wv = weave(N, L, B, oc); c = K.mix(N, L, 1, c, K.ramp(N, L, wv, [(.0, (.72, .70, .67)), (.75, (1.12, 1.11, 1.10))]), 'MULTIPLY'); fo = K.nz(N, L, 1, 5, .6, (9, 9, 1.6), oc); hh = K.bump(N, L, fo, .55, .05, nrm); L.new(K.bump(N, L, wv, .6, .0018, hh), B.inputs['Normal'])
        tr = N.new('ShaderNodeBsdfTranslucent'); L.new(c, tr.inputs[0]); ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .25; ot = next(q for q in N if q.type == 'OUTPUT_MATERIAL'); L.new(B.outputs[0], ms.inputs[1]); L.new(tr.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], ot.inputs[0])
    else:
        ln = K.nz(N, L, 1, 7, .65, (55, 55, 3) , oc); c = K.mix(N, L, .8, c, K.ramp(N, L, ln, [(.34, (.45, .40, .34)), (.5, (1, 1, 1)), (.68, (1.22, 1.2, 1.15))]), 'MULTIPLY'); L.new(K.bump(N, L, ln, .5, .003, nrm), B.inputs['Normal'])
    L.new(c, ip)


for m in bpy.data.materials:
    if not m.use_nodes: continue
    b_ = m.name.split('.')[0]
    if b_ == 'MS01_Bamboo' or b_ == 'G_Bamboo': redo(m, (.46, .35, .20), 'bamboo')
    elif b_[:1] == 'H' and b_[3:] == '_Bamboo': redo(m, (.66, .52, .34), 'bamboo')
    elif b_ == 'MS01_Wood': redo(m, (.62, .50, .38), 'wood')
    elif b_ == 'MS01_Cloth': redo(m, (.74, .67, .55), 'cloth')
    elif b_ in ('MS01_Burlap', 'G_Textile', 'G_Textile2'): redo(m, (.62, .52, .38), 'cloth')
# ---- 原型：麻袋 4、陶罐 6、布料 3
def mat(name, f): m = bpy.data.materials.new(name); N, L, B = K.nodes(m); f(N, L, B, N.new('ShaderNodeTexCoord').outputs['Object']); return m
def _bur(N, L, B, oc):
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(oc, sp.inputs[0]); cy = N.new('ShaderNodeCombineXYZ'); L.new(K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'ARCTAN2', sp.outputs[1], sp.outputs[0]), .22), cy.inputs[0]); L.new(sp.outputs[2], cy.inputs[2]); oc0 = oc; oc = cy.outputs[0]      # 布紋繞著袋身走，不要投影出年輪
    wv = weave(N, L, B, oc, 900); c = K.ramp(N, L, K.nz(N, L, 6, 7, .65, None, oc), [(.32, (.135, .092, .048)), (.5, (.265, .195, .110)), (.7, (.40, .315, .195))]); L.new(K.mix(N, L, 1, c, K.ramp(N, L, wv, [(0, (.55, .52, .48)), (.8, (1.2, 1.18, 1.15))]), 'MULTIPLY'), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .96; B.inputs['Specular IOR Level'].default_value = .12; L.new(K.bump(N, L, wv, .9, .003, K.bump(N, L, K.nz(N, L, 1, 5, .6, (14, 14, 3), oc), .7, .03)), B.inputs['Normal'])
M_SACK = mat('MKT_Burlap', _bur)
def _grain(c0, c1):
    def f(N, L, B, oc): oi = K.nz(N, L, 75, 2, .5, None, oc); L.new(K.ramp(N, L, oi, [(.35, c0), (.65, c1)]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .6
    return f
M_GR = [mat('MKT_Rice', _grain((.42, .34, .20), (.68, .60, .44))), mat('MKT_Soy', _grain((.34, .22, .07), (.58, .42, .17))), mat('MKT_RedBean', _grain((.11, .016, .012), (.27, .045, .030))), mat('MKT_Millet', _grain((.40, .24, .04), (.62, .42, .10)))]
def _glaze(c0, c1, c2):
    def f(N, L, B, oc):      # 醬釉：往下流的深淺、底部沒上釉露出陶土
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(oc, sp.inputs[0]); dr = K.nz(N, L, 1, 6, .6, (12, 12, 1.8), oc); v = K.nz(N, L, 5, 6, .6, None, oc); c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', dr, .6), K.mth(N, L, 'MULTIPLY', v, .4)), [(.36, c0), (.5, c1), (.64, c2)])
        ft = K.mask(N, L, K.mth(N, L, 'ADD', sp.outputs[2], K.mth(N, L, 'MULTIPLY', dr, .09)), .075, .085); c = K.mix(N, L, ft, K.ramp(N, L, v, [(.3, (.13, .085, .05)), (.7, (.27, .185, .115))]), c); L.new(c, B.inputs['Base Color']); L.new(K.ramp(N, L, ft, [(0, (.9,) * 3), (1, (.26,) * 3)]), B.inputs['Roughness']); L.new(K.bump(N, L, K.nz(N, L, 1, 3, .5, (4, 4, 70), oc), .25, .004), B.inputs['Normal'])
    return f
M_GZ = [mat('MKT_GlazeBrown', _glaze((.028, .011, .005), (.095, .036, .013), (.21, .088, .030))), mat('MKT_GlazeBlack', _glaze((.010, .008, .007), (.032, .023, .017), (.10, .064, .038))), mat('MKT_GlazeOlive', _glaze((.022, .023, .013), (.058, .056, .030), (.125, .108, .060)))]
def _print(N, L, B, oc):      # 藍印花布
    uv = N.new('ShaderNodeTexCoord').outputs['UV']; vr = N.new('ShaderNodeTexVoronoi'); vr.inputs['Scale'].default_value = 7; vr.inputs['Randomness'].default_value = .12; L.new(uv, vr.inputs['Vector']); d = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', vr.outputs['Distance'], .24)), .03, .06)); d2 = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vr.outputs['Distance'], .07, .10)); pt = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MAXIMUM', d, d2), K.mask(N, L, K.nz(N, L, 30, 4, .6, None, uv), .36, .5))
    wv = weave(N, L, B, oc, 1300); c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', pt, .85), K.ramp(N, L, K.nz(N, L, 4, 6, .6, None, oc), [(.3, (.018, .030, .075)), (.7, (.052, .080, .165))]), (.50, .50, .46)); L.new(K.mix(N, L, 1, c, K.ramp(N, L, wv, [(0, (.7,) * 3), (.8, (1.15,) * 3)]), 'MULTIPLY'), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; L.new(K.bump(N, L, wv, .5, .0015), B.inputs['Normal'])
def _plain(c0, c1):
    def f(N, L, B, oc): wv = weave(N, L, B, oc, 1300); L.new(K.mix(N, L, 1, K.ramp(N, L, K.nz(N, L, 4, 6, .6, None, oc), [(.3, c0), (.7, c1)]), K.ramp(N, L, wv, [(0, (.7,) * 3), (.8, (1.15,) * 3)]), 'MULTIPLY'), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; L.new(K.bump(N, L, wv, .5, .0015), B.inputs['Normal'])
    return f
M_CL = [mat('MKT_BluePrint', _print), mat('MKT_Madder', _plain((.13, .030, .020), (.26, .075, .048))), mat('MKT_Hemp', _plain((.20, .155, .095), (.36, .295, .20)))]


def mesh(name, V, F, MI, mats, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', MI); me.polygons.foreach_set('use_smooth', [True] * len(F))
    if uv:
        ul = me.uv_layers.new(name='UVMap')
        for l in me.loops: ul.data[l.index].uv = uv[l.vertex_index]
    return me


def rev(prof, seg, wob, sd, V, F, MI, mi):      # 旋轉體，每一圈可以變形
    b = len(V); n = len(prof)
    for i, (r, z) in enumerate(prof):
        for j in range(seg): a = 6.2832 * j / seg; k, dz = wob(i / (n - 1), a, z); V.append(Vector((r * k * math.cos(a), r * k * math.sin(a), z + dz)))
    for i in range(n - 1):
        for j in range(seg): F.append((b + i * seg + j, b + i * seg + (j + 1) % seg, b + (i + 1) * seg + (j + 1) % seg, b + (i + 1) * seg + j)); MI.append(mi)


def sack(k):
    sd = Vector((k * 7.3, 2, 5)); V, F, MI = [], [], []; R0 = .205 + .02 * (k % 2); H = .40 + .05 * (k % 3); ph = MK.uniform(0, 6)
    P = [(0, .004), (R0 * .7, .0), (R0 * .95, .015), (R0 * 1.06, .06), (R0 * 1.12, .13), (R0 * 1.10, .21), (R0 * 1.02, H * .72), (R0 * .94, H * .86), (R0 * .93, H * .93), (R0 * .99, H * .97), (R0 * 1.06, H), (R0 * 1.08, H + .022), (R0 * 1.03, H + .040), (R0 * .95, H + .038), (R0 * .90, H + .018), (R0 * .88, H - .03)]
    P2 = []
    for (a, b), (c, d) in zip(P[:-1], P[1:]): P2 += [(a + (c - a) * t / 3, b + (d - b) * t / 3) for t in range(3)]
    P2.append(P[-1])
    def wob(t, a, z):
        q = Vector((math.cos(a), math.sin(a), 0)); u = max(0, min(1, z / H)); fold = math.sin(a * 9 + ph + 2 * noise.noise(sd + q * 1.5)) * .024 * max(0, 1 - abs(u - .86) * 3.2); sag = .07 * noise.noise(sd + q * 1.1 + Vector((0, 0, z * 4))) + .03 * noise.noise(sd + q * 3 + Vector((0, 0, z * 9))); sq = 1 + .05 * math.cos(2 * a + ph); return (1 + fold + sag) * sq, .018 * noise.noise(sd + q * 2 + Vector((0, 0, 9))) * u
    rev(P2, 56, wob, sd, V, F, MI, 0); b = len(V)
    rev([(.0001, H + .035), (R0 * .3, H + .028), (R0 * .6, H + .012), (R0 * .93, H - .016)], 40, lambda t, a, z: (1, .006 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, t * 4)))), sd, V, F, MI, 1)
    for _ in range(520):      # 一粒粒的米、豆
        r = R0 * .90 * math.sqrt(MK.random()); a = MK.uniform(0, 6.283); z = H + .035 - .05 * (r / (R0 * .93)) ** 1.6 + .002; s = MK.uniform(.0042, .0062); e = MK.uniform(0, 3.14); ca, sa = math.cos(e) * s * 1.45, math.sin(e) * s * 1.45; c = Vector((r * math.cos(a), r * math.sin(a), z)); b = len(V); V += [c + Vector((ca, sa, 0)), c + Vector((-sa * .6, ca * .6, 0)), c - Vector((ca, sa, 0)), c + Vector((sa * .6, -ca * .6, 0)), c + Vector((0, 0, s)), c - Vector((0, 0, s))]
        for i in range(4): F += [(b + i, b + (i + 1) % 4, b + 4), (b + (i + 1) % 4, b + i, b + 5)]; MI += [1, 1]
    return mesh(f'MKT_Sack{k}', V, F, MI, [M_SACK, M_GR[k]])


JAR = [[(0, 0), (.085, 0), (.095, .01), (.135, .10), (.165, .20), (.168, .27), (.145, .335), (.100, .375), (.092, .39), (.108, .405), (.112, .418), (.100, .425), (.085, .415), (.083, .36)],
       [(0, 0), (.07, 0), (.078, .01), (.100, .07), (.135, .15), (.150, .20), (.130, .26), (.075, .30), (.050, .325), (.048, .36), (.064, .375), (.066, .388), (.05, .390), (.04, .375), (.038, .33)],
       [(0, 0), (.12, 0), (.13, .012), (.175, .07), (.205, .15), (.200, .22), (.180, .255), (.190, .27), (.196, .285), (.180, .292), (.168, .28), (.165, .22)]]
def jar(k):
    V, F, MI = [], [], []; P = JAR[k % 3]; P2 = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for t in range(5): u = t / 5; P2.append(tuple(.5 * (2 * p1[q] + (p2[q] - p0[q]) * u + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * u * u + (3 * p1[q] - p0[q] - 3 * p2[q] + p3[q]) * u ** 3) for q in (0, 1)))
    P2.append(P[-1]); P2 = [(max(.0001, r), z) for r, z in P2]; rev(P2, 52, lambda t, a, z: (1 + .010 * math.sin(a * 2 + k) + .006 * math.sin(z * 190), 0), Vector((k, 0, 0)), V, F, MI, 0)
    if k in (0, 1, 3):      # 布蓋：蓋住罐口，用繩子紮住，下襬散開
        r0 = P[-3][0] + .008 if k != 1 else .074; z0 = max(p[1] for p in P); rev([(.0001, z0 + .016), (r0 * .6, z0 + .014), (r0 * .95, z0 + .008), (r0 * 1.04, z0 - .006), (r0 * .98, z0 - .030), (r0 * 1.02, z0 - .045), (r0 * 1.22, z0 - .075), (r0 * 1.36, z0 - .098)], 64, lambda t, a, z: (1 + (.10 * math.sin(a * 11 + k) + .05 * math.sin(a * 5)) * max(0, t - .45) * 1.6, .010 * math.sin(a * 4 + k) * t), Vector(), V, F, MI, 1)
        for q in range(3): rev([(r0 * 1.02 + .006 * math.cos(u), z0 - .030 - .009 * q + .006 * math.sin(u)) for u in [6.2832 * i / 8 for i in range(9)]], 40, lambda t, a, z: (1, 0), Vector(), V, F, MI, 2)
    return mesh(f'MKT_Jar{k}', V, F, MI, [M_GZ[(0, 1, 0, 2, 1, 0)[k]], M_CL[(2, 1, 0, 0, 2, 1)[k]], M_SACK])


def drape(k):      # 搭在桌沿的一塊布：一半在桌上，一半垂下來（local：桌沿 y=0，往 −Y 垂）
    W, A, D = .46 + .06 * k, .20, .42 - .05 * k; nu, nv = 40, 60; V, F, MI, U = [], [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, s = i / nu - .5, j / nv * (A + D); w = max(0, s - A); bn = min(1, w / .03); fo = .018 * math.sin(u * 19 + k) * min(1, w * 5) + .012 * math.sin(u * 37 + w * 6) * min(1, w * 3); y = A - s if s < A else -.012 * bn - fo * .9 - .010; z = .006 + .004 * noise.noise(Vector((u * 9, s * 9, k))) if s < A else .006 * (1 - bn) - w; V.append(Vector((u * W * (1 + .05 * w) + .02 * w * math.sin(s * 9), y, z))); U.append((u * W * 2.2, s * 2.2))
    for i in range(nu):
        for j in range(nv): a = i * (nv + 1) + j; F.append((a, a + nv + 1, a + nv + 2, a + 1)); MI.append(0)
    return mesh(f'MKT_Drape{k}', V, F, MI, [M_CL[k]], U)


SK, JR, DR = [sack(k) for k in range(4)], [jar(k) for k in range(6)], [drape(k) for k in range(3)]; print('MARKET PROTOS', round(time.time() - _mt0), flush=True)
def kinds(*p): return sorted(k for k in DIM if k.startswith(p))
bag = {}
def pick_(*p):
    if not bag.get(p): bag[p] = kinds(*p); MK.shuffle(bag[p])
    return bag[p].pop()
VEG_K = ('ST01_BambooShoot', 'ST01_Cabbage', 'ST01_Eggplant', 'ST01_Gourd', 'ST01_Radish', 'ST01_SweetPotato', 'ST01_Pumpkin', 'ST01_Scallion'); bpy.context.view_layer.update(); NP = 0
_pv = bpy.data.objects['PZ_Paving']; _pm = _pv.matrix_world; PVT = BVHTree.FromPolygons([_pm @ v.co for v in _pv.data.vertices], [tuple(q.vertices) for q in _pv.data.polygons])
def floor(MW, x, y, r):      # 地上的東西站在石板上，不陷進去也不浮著
    hs = []
    for a, b in ((0, 0), (.6, 0), (-.6, 0), (0, .6), (0, -.6)): q = MW @ Vector((x + a * r, y + b * r, 0)); h = PVT.ray_cast(Vector((q.x, q.y, q.z + .6)), Vector((0, 0, -1)), 1.5); hs.append(h[0].z - q.z if h[0] else 0)
    return max(hs) - .006
ALLM = [(o, o.matrix_world.translation.copy()) for o in bpy.data.objects if o.type == 'MESH' and max(o.dimensions) < 2.2]
for k_ in range(17):
    st = bpy.data.objects.get(f'A1_Stall{k_}')
    if not st: continue
    MW = st.matrix_world.copy(); inv = MW.inverted(); OC = []
    for o in st.children_recursive:      # 舊的光滑米袋
        if o.name.startswith('Goods_Sack'): o.hide_render = True
    PC = [sum((inv @ q.matrix_world @ Vector(v) for v in q.bound_box), Vector()) / 8 for q in st.children_recursive if q.name.startswith('MS01_Pole')]
    for o, t in ALLM:
        if (t.xy - MW.translation.xy).length > 3.2 or o.hide_render or o.name.startswith(('MS01_Pole', 'MS01_Beam', 'MS01_Awn', 'MS01_Hang', 'MS01_Rope', 'MS01_Brace', 'PZ', 'V_', 'MS01_TopS', 'MS01_Plank', 'MS01_Slat', 'MS01_TableC', 'MS01_Apron', 'MS01_Leg', 'MS01_Shelf')): continue
        P = [inv @ o.matrix_world @ Vector(v) for v in o.bound_box]; a, b = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
        if not o.name.startswith(('MS01', 'MKT')) and a[2] < .9 and any(a[0] - .02 < c.x < b[0] + .02 and a[1] - .02 < c.y < b[1] + .02 for c in PC): o.hide_render = True; print('POLE HIT', k_, o.name); continue      # 舊貨套在柱子上的拿掉
        OC.append((a, b))
    SB = {}
    for o in st.children_recursive:      # 每一攤大小不同：讀自己的桌子、柱子、掛桿
        if o.type != 'MESH' or not o.name.startswith('MS01_'): continue
        n_ = o.name.split('.')[0]; P = [inv @ o.matrix_world @ Vector(v) for v in o.bound_box]; SB[n_] = ([min(q[i] for q in P) for i in range(3)], [max(q[i] for q in P) for i in range(3)])
    tp = [v for n_, v in SB.items() if n_.startswith('MS01_Plank')] or [((SB['MS01_Leg0'][0][0] - .06, SB['MS01_Leg0'][0][1] - .02, .75), (SB['MS01_Leg3'][1][0] + .06, SB['MS01_Leg3'][1][1] + .02, .78))]
    TX, TF, TB = max(v[1][0] for v in tp) - .02, min(v[0][1] for v in tp), max(v[1][1] for v in tp); cl = [v[0][1] for n_, v in SB.items() if n_.startswith(('MS01_TableC', 'MS01_Apron'))]; DF = min([TF] + [c for c in cl if c > TF - .2]) - .006
    (hx0, hy0, hz0), (hx1, hy1, hz1) = SB['MS01_HangRail']; HY, PX, PY = (hy0 + hy1) / 2, (SB['MS01_Pole1'][0][0] + SB['MS01_Pole1'][1][0]) / 2, (SB['MS01_Pole1'][0][1] + SB['MS01_Pole1'][1][1]) / 2
    for n_, (a, b) in SB.items():      # 柱子和繩樁佔位
        if n_.startswith(('MS01_Pole', 'MS01_Stake')): OC.append((a, b))
    for s_ in (-1, 1):      # 拉繩從柱頂斜到地樁，只擋靠近地面那一段
        if f'MS01_Stake{s_}' in SB: a, b = SB[f'MS01_Stake{s_}']; OC.append(((min(a[0], a[0] - s_ * .14), a[1], 0), (max(b[0], b[0] - s_ * .14), b[1] + .14, .5)))
    def free(x, y, r, z0, z1): return not any(a[0] - r * .85 < x < b[0] + r * .85 and a[1] - r * .85 < y < b[1] + r * .85 and a[2] < z1 and b[2] > z0 for a, b in OC)
    def take(x, y, r, z0, z1): OC.append(((x - r, y - r, z0), (x + r, y + r, z1)))
    def put(rel, x, y, z, rz, s):
        global NP
        r = place_asset(VB_ + rel + '_v001.glb', (0, 0, 0), 0, 1, tag='MKT_P')
        if r: r.matrix_world = MW @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(s, 4); NP += 1
    def own(me, x, y, z, rz, s=1.):
        global NP
        o = bpy.data.objects.new('MKT_' + me.name, me); sc.collection.objects.link(o); o.matrix_world = MW @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(s, 4); NP += 1
    th = ('dry', 'veg', 'jar', 'mix', 'herb')[(k_ * 3 + 1) % 5]; zt = .795
    def tray(x, y, rr, z):      # 一盤貨
        t = MK.choice(('dry', 'veg', 'herb')) if th in ('mix', 'jar') else th; k = pick_('BK01_ShallowTray'); s = rr / max(DIM[k][1][:2]); put(k, x, y, z, 0 if 'Tray_F' in k else MK.uniform(0, 6.28), s); rin = min(DIM[k][1][:2]) * s
        if t == 'dry': g = pick_('ST01_Beans', 'ST01_Rice', 'ST01_ChiliTray') ; g = g if 'ChiliTray' not in g else pick_('ST01_Beans'); put(g, x, y, z + .02 * s, MK.uniform(0, 6.28), rin * .88 / DIM[g][1][0])
        elif t == 'herb':
            a0 = MK.uniform(0, 3.14)
            for i in range(3): g = pick_('ST01_Herb'); d = (i - 1) * rin * .46; put(g, x - d * math.sin(a0), y + d * math.cos(a0), z + .02 * s, a0 + MK.uniform(-.2, .2), min(1.1, rin * .9 / DIM[g][1][0]))
        else:
            g = pick_(*VEG_K); ext = max(max(abs(q) for q in DIM[g][0][:2]), max(DIM[g][1][:2])); n = 3 if ext < .2 else 1; a0 = MK.uniform(0, 6.28)
            for i in range(n): d = 0 if n == 1 else rin * .42; put(g, x + d * math.cos(a0 + 2.094 * i), y + d * math.sin(a0 + 2.094 * i), z + .022 * s, MK.uniform(0, 6.28), min(1.05, rin * (.95 if n == 1 else .62) / ext))
    for rr in (.24, .20, .165, .13):      # 桌面：從大到小塞，塞到沒有大空位
        for _ in range(70):
            x, y = MK.uniform(-TX + rr * .95, TX - rr * .95), MK.uniform(TF + rr * .95, TB - rr * .9)
            if not free(x, y, rr, zt - .02, zt + .30): continue
            take(x, y, rr, zt, zt + .25)
            if rr > .18 and MK.random() < (.75 if th != 'jar' else .25): tray(x, y, rr, zt)
            elif rr > .15 and MK.random() < .35: k = pick_('BK01_RoundBasket'); s = rr / max(DIM[k][1][:2]); put(k, x, y, zt, MK.uniform(0, 6.28), s); g = pick_('ST01_Beans', 'ST01_Rice'); put(g, x, y, zt + DIM[k][1][2] * s * .72, MK.uniform(0, 6.28), rr * .74 / DIM[g][1][0])
            else: j = MK.randrange(6); own(JR[j], x, y, zt, MK.uniform(0, 6.28), rr / (max(p[0] for p in JAR[j % 3]) + .01))
    x = hx0 + .12      # 橫桿：一串串掛貨
    while x < hx1 - .1:
        if free(x, HY, .06, hz0 - .45, hz0 - .1) and MK.random() < .8: k = pick_(*MK.choice((('YP08_ChiliString',), ('YP08_GarlicString',), ('YP08_CornBunch',), ('YP08_HerbBundle',), ('YP08_HerbBundle',)))); H = DIM[k][1][2]; s = min(1.0, MK.uniform(.42, .60) / H); put(k, x, HY, hz0 + .02 - H * s, MK.uniform(0, 6.28), s); take(x, HY, .07, hz0 - .55, hz0)
        x += MK.uniform(.15, .23)
    G = [(x * PX / 1.09, PY - .24 - MK.uniform(0, .10)) for x in (-.74, -.36, .05, .45, .76)] + [(x * PX / 1.09, PY - .68 - MK.uniform(0, .1)) for x in (-.6, -.15, .62)] + [(s * (PX + .34), y) for s in (-1, 1) for y in (-.45, .02, .5)]; MK.shuffle(G); ng = 0
    for x, y in G:      # 地上：麻袋、大罐、竹籃
        r = MK.uniform(.19, .25)
        if not free(x, y, r, 0, .5) or MK.random() < .16: continue
        take(x, y, r, 0, .5); t = MK.random(); ng += 1; zf = floor(MW, x, y, r)
        if t < .40: own(SK[MK.randrange(4)], x, y, zf, MK.uniform(0, 6.28), r / .235)
        elif t < .68: j = MK.choice((0, 1, 3, 4)); own(JR[j], x, y, zf, MK.uniform(0, 6.28), r / (max(p[0] for p in JAR[j % 3])) * .95)
        else: k = pick_('BK01_RoundBasket'); s = r * 1.05 / max(DIM[k][1][:2]); put(k, x, y, zf, MK.uniform(0, 6.28), s); g = pick_(*VEG_K) if MK.random() < .5 else pick_('ST01_Beans'); ext = max(max(abs(q) for q in DIM[g][0][:2]), max(DIM[g][1][:2])); put(g, x, y, zf + DIM[k][1][2] * s * .70, MK.uniform(0, 6.28), r * .78 / ext)
    for x in ([MK.uniform(-.6, .6)] if k_ % 2 else [-.5 + MK.uniform(-.1, .1), .42 + MK.uniform(-.1, .1)]): own(DR[MK.randrange(3)], x, DF, zt + .006, 0)
print('MARKET', NP, round(time.time() - _mt0), flush=True)
