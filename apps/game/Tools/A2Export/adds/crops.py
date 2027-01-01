# A2 新加的作物：蕎麥花、修剪過的茶樹。各做幾個原型，場景用實例撒
#   python bl.py <log> -b --factory-startup -P ../a2-plan/adds/crops.py -- [shot]
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
import hk
AD = 'D:/chengtian/4-素材與快取/a2-plan/adds/'; Rn = random.Random(77); PR = []


def leafmat(name, a, b, tr, rough=.5, k=.28):
    m = MB(name); c = m.mix(m.at('tone'), a, b); m.col(c, rough); t = m.N.new('ShaderNodeBsdfTranslucent'); m.L.new(m.mul(c, tr), t.inputs[0]); mx = m.N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = k; out = next(n for n in m.N if n.type == 'OUTPUT_MATERIAL'); m.L.new(m.B.outputs[0], mx.inputs[1]); m.L.new(t.outputs[0], mx.inputs[2]); m.L.new(mx.outputs[0], out.inputs[0]); return m.m


GL = leafmat('BW_Leaf', (.030, .075, .016), (.085, .150, .030), (1.5, 1.6, .7)); FL = leafmat('BW_Flower', (.52, .44, .43), (.70, .66, .62), (1., .9, .9), .7, .35); SM = mat_plain('BW_Stem', (.17, .040, .028), (.24, .085, .045), 20, .6)
TL = leafmat('TEA_Leaf', (.010, .036, .009), (.105, .190, .026), (1.5, 1.7, .5), .36, .22); TD = mat_plain('TEA_Inner', (.004, .009, .003), (.012, .022, .007), 9, .95); TS = mat_plain('TEA_Stem', (.05, .035, .022), (.10, .07, .045), 14, .9)


def leaf(A, p, d, up, L, w, tone, fold=.25, droop=.2):
    """中間有折的葉：6 個面，尖端下垂"""
    d = nrm(d); s = nrm(np.cross(d, up)); n = np.cross(s, d); c = [p, p + d * L * .35 + n * L * .03, p + d * L * .70 - n * L * droop * .35, p + d * L - n * L * droop]; e = [w * .78, w * .72]
    V = [c[0], c[1] - s * e[0] + n * w * fold, c[1], c[1] + s * e[0] + n * w * fold, c[2] - s * e[1] + n * w * fold * .8, c[2], c[2] + s * e[1] + n * w * fold * .8, c[3]]; A.append((V, tone))


def put(A, L):
    F0 = np.array([[0, 2, 1, -1], [0, 3, 2, -1], [1, 2, 5, 4], [2, 3, 6, 5], [4, 5, 7, -1], [5, 6, 7, -1]]); n = len(L); V = np.array([v for v, _ in L]).reshape(-1, 3); F = np.concatenate([np.where(F0 >= 0, F0 + 8 * i, -1) for i in range(n)]); A.add(V, F, None, np.repeat([t for _, t in L], 8))


for k in range(5):       # 蕎麥：紅梗、心形葉、一團團小白花
    A = [Acc('BWa%d_%s' % (k, m.name.split('_')[1]), m) for m in (GL, FL, SM)]; PR.append(('BWa%d' % k, A)); G, F, S = A; LV, FV = [], []; H = Rn.uniform(.46, .66)
    for j in range(Rn.randint(4, 6)):
        a = Rn.uniform(0, 6.28); lean = Rn.uniform(.06, .22); p0 = V3(Rn.gauss(0, .06), Rn.gauss(0, .06), 0); h = H * Rn.uniform(.8, 1.12); P = [p0 + V3(math.cos(a) * lean * t ** 1.5, math.sin(a) * lean * t ** 1.5, h * t) for t in np.linspace(0, 1, 6)]
        for q, r in zip(P[:-1], P[1:]): pole(S, q, r, .0036, .0030, 5, 0, tone=.5, seg=9)
        for t in np.linspace(.18, .92, 8):
            i = min(4, int(t * 5)); q = P[i] + (P[i + 1] - P[i]) * (t * 5 - i); b = a + t * 14 + Rn.uniform(-.5, .5); d = V3(math.cos(b), math.sin(b), .35); leaf(LV, q + d * .02, d, Z, .062 * (1.35 - t * .75), .030 * (1.35 - t * .75), Rn.uniform(.1, .9))
            if t > .45:
                c = q + nrm(d) * .035 + Z * .03; pole(S, q, c, .0018, sides=4, wob=0, seg=9)
                for _ in range(9): e = V3(Rn.gauss(0, .013), Rn.gauss(0, .013), Rn.gauss(.006, .010)); u = nrm(e + Z * .012 + d * .008); [leaf(FV, c + e, nrm(np.cross(u, V3(math.cos(g), math.sin(g), .1))) + u * .5, u, .0095, .0050, Rn.uniform(.2, 1), .1, 0) for g in (0, 1.26, 2.51, 3.77, 5.03)]
        c = P[-1]
        for _ in range(22): e = V3(Rn.gauss(0, .021), Rn.gauss(0, .021), Rn.gauss(.012, .012)); u = nrm(e + Z * .03); [leaf(FV, c + e, nrm(np.cross(u, V3(math.cos(g), math.sin(g), .1))) + u * .5, u, .0105, .0055, Rn.uniform(.2, 1), .1, 0) for g in (0, 1.26, 2.51, 3.77, 5.03)]
    put(G, LV); put(F, FV)
for k in range(4):       # 茶樹：修成圓頂，外層密葉、頂上嫩芽
    A = [Acc('TBa%d_%s' % (k, m.name.split('_')[1]), m) for m in (TL, TD, TS)]; PR.append(('TBa%d' % k, A)); G, D, S = A; LV = []; W, H = Rn.uniform(.52, .60), Rn.uniform(.70, .80); sd = k * 7.7
    surf = lambda a, t: (lambda e: V3(W * e * math.sin(t) ** .72 * math.cos(a), W * e * math.sin(t) ** .72 * math.sin(a), .16 + (H - .16) * e * max(0., math.cos(t)) ** .62))(1 + .09 * noise.noise(Vector((math.cos(a) * 1.7 + sd, math.sin(a) * 1.7, t * 1.6))) + .05 * noise.noise(Vector((math.cos(a) * 5 + sd, math.sin(a) * 5, t * 5))))
    V = [surf(j / 20 * 6.2832, max(.02, i / 9 * 1.55)) * V3(.80, .80, .86) for i in range(10) for j in range(21)]; D.add(V, grid_f(10, 21), None, .4)
    for _ in range(5): a = Rn.uniform(0, 6.28); pole(S, (Rn.gauss(0, .04), Rn.gauss(0, .04), -.08), (math.cos(a) * .22, math.sin(a) * .22, .34), .014, .010, 6, .01)
    for _ in range(2300):
        a, t = Rn.uniform(0, 6.2832), math.acos(1 - Rn.random() ** .92); p = surf(a, max(.03, min(1.56, t))); n = nrm(p - V3(0, 0, .12)); d = nrm(n * Rn.uniform(.5, 1.1) + V3(Rn.gauss(0, .6), Rn.gauss(0, .6), Rn.gauss(.25, .4))); top = max(0, n[2]); young = Rn.random() < .22 * top + .04; leaf(LV, p - n * Rn.uniform(.015, .05), d, n + V3(Rn.gauss(0, .25), Rn.gauss(0, .25), 0), Rn.uniform(.040, .066) * (.8 if young else 1), Rn.uniform(.013, .019), min(1, max(0, (.80 if young else .28) + .22 * (top - .4) + Rn.gauss(0, .11))))
    put(G, LV)
c = bpy.data.collections.new('A2_CROPS'); bpy.context.scene.collection.children.link(c)
for n, A in PR:
    for a in A: a.obj(c)
print('HK A2_CROPS', {n: sum(a.n for a in A) for n, A in PR}, flush=True); bpy.ops.wm.save_as_mainfile(filepath=AD + 'A2_CROPS.blend')
if 'shot' in sys.argv:
    def lay(pre, n, x0, x1, y0, y1, dx, dy, jit):
        g = [[o for o in c.objects if o.name.startswith(p + '_')] for p, _ in PR if p.startswith(pre)]
        for i, y in enumerate(np.arange(y0, y1, dy)):
            for x in np.arange(x0, x1, dx):
                q = Rn.choice(g); X, Y, r, s = x + Rn.gauss(0, jit), y + Rn.gauss(0, jit), Rn.uniform(0, 6.28), Rn.uniform(.88, 1.1)
                for o in q: e = bpy.data.objects.new(o.name + '_i', o.data); c.objects.link(e); e.location = (X, Y, 0); e.rotation_euler.z = r; e.scale = (s,) * 3
    lay('BWa', 0, -4, 4, 0, 6, .24, .24, .07); lay('TBa', 0, 20, 30, 0, 9, .62, 1.6, .04)
    hk.HD = AD; hk.studio([('crops_bw', (0, -2.4, 1.35), (0, 2.2, .35), 28, (1240, 620)), ('crops_tea', (22, -3.2, 1.7), (25.5, 4, .5), 28, (1240, 620))])
