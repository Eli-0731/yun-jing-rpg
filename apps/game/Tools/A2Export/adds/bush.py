# A2 灌木：一團團圓的、葉子茂密；純綠、小白花、粉紫花三種。取代原本又暗又稀的灌木
#   python bl.py <log> -b --factory-startup -P ../a2-plan/adds/bush.py -- [shot]
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
import hk
AD = 'D:/chengtian/4-素材與快取/a2-plan/adds/'; Rn = random.Random(2026); PR = []


def leafmat(name, a, b, tr, rough=.5, k=.28):
    m = MB(name); c = m.mix(m.at('tone'), a, b); m.col(c, rough); t = m.N.new('ShaderNodeBsdfTranslucent'); m.L.new(m.mul(c, tr), t.inputs[0]); mx = m.N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = k; out = next(n for n in m.N if n.type == 'OUTPUT_MATERIAL'); m.L.new(m.B.outputs[0], mx.inputs[1]); m.L.new(t.outputs[0], mx.inputs[2]); m.L.new(mx.outputs[0], out.inputs[0]); return m.m


LA = leafmat('BS_LeafA', (.022, .058, .012), (.150, .215, .034), (1.5, 1.6, .55), .45); LB = leafmat('BS_LeafB', (.030, .060, .014), (.185, .205, .036), (1.5, 1.5, .5), .5); FW = leafmat('BS_White', (.60, .58, .50), (.74, .72, .66), (1, 1, .9), .7, .35); FP = leafmat('BS_Pink', (.36, .13, .27), (.56, .27, .43), (1, .8, .9), .7, .35); FY = mat_plain('BS_Yolk', (.45, .28, .03), (.58, .38, .05), 30, .7); IN = mat_plain('BS_Inner', (.002, .005, .001), (.007, .014, .003), 9, .95); TW = mat_plain('BS_Twig', (.055, .036, .022), (.115, .078, .048), 14, .9)
F0 = np.array([[0, 2, 1, -1], [0, 3, 2, -1], [1, 2, 5, 4], [2, 3, 6, 5], [4, 5, 7, -1], [5, 6, 7, -1]])


def leaf(L_, p, d, up, L, w, tone, fold=.25, droop=.25):
    d = nrm(d); s = nrm(np.cross(d, up)); n = np.cross(s, d); c = [p, p + d * L * .35 + n * L * .03, p + d * L * .70 - n * L * droop * .35, p + d * L - n * L * droop]; e = [w, w * .85]
    L_.append(([c[0], c[1] - s * e[0] + n * w * fold, c[1], c[1] + s * e[0] + n * w * fold, c[2] - s * e[1] + n * w * fold * .8, c[2], c[2] + s * e[1] + n * w * fold * .8, c[3]], tone))


def put(A, L):
    if L: n = len(L); A.add(np.array([v for v, _ in L]).reshape(-1, 3), np.concatenate([np.where(F0 >= 0, F0 + 8 * i, -1) for i in range(n)]), None, np.repeat([t for _, t in L], 8))


def bush(name, W, H, lobes, leaves, L0, mat, flower=None, nf=0):
    A = {k: Acc(name + '_' + k, m) for k, m in (('Leaf', mat), ('Inner', IN), ('Twig', TW), ('White', FW), ('Pink', FP), ('Yolk', FY))}; PR.append((name, list(A.values()))); LV, FV = [], []; B = []; sd = Rn.uniform(0, 99)
    for i in range(lobes):
        a = i / lobes * 6.283 + Rn.uniform(-.4, .4); r = 0 if i == 0 else W * Rn.uniform(.38, .66); h = H * (Rn.uniform(.80, 1.) if i == 0 else Rn.uniform(.45, .80)); R_ = W * (Rn.uniform(.52, .62) if i == 0 else Rn.uniform(.34, .50)); B.append((V3(math.cos(a) * r, math.sin(a) * r, h - R_ * .62), R_, R_ * .78))
    for c, r, h in B:       # 內層暗團、枝
        V = [c + V3(math.cos(j / 14 * 6.2832) * math.sin(i / 7 * math.pi) * r * .64, math.sin(j / 14 * 6.2832) * math.sin(i / 7 * math.pi) * r * .64, math.cos(i / 7 * math.pi) * h * .64) * (1 + .1 * noise.noise(Vector((i * .7, j * .5, sd)))) for i in range(8) for j in range(15)]; V = [V3(v[0], v[1], max(.02, v[2])) for v in V]; A['Inner'].add(V, grid_f(8, 15), None, .4)
        for _ in range(3): q = c + V3(Rn.gauss(0, r * .3), Rn.gauss(0, r * .3), h * .2); m = q * V3(.45, .45, .5) + V3(Rn.gauss(0, .03), Rn.gauss(0, .03), 0); pole(A['Twig'], (Rn.gauss(0, .05), Rn.gauss(0, .05), -.06), m, .017, .012, 6, .012, seg=.2); pole(A['Twig'], m, q, .012, .005, 5, .012, seg=.2)
    wt = np.array([r * r for _, r, _ in B]); wt /= wt.sum(); cnt = 0; tries = 0
    while cnt < leaves and tries < leaves * 5:
        tries += 1; i = Rn.choices(range(lobes), wt)[0]; c, r, h = B[i]; th, ph = Rn.uniform(0, 6.2832), math.acos(Rn.uniform(-.55, 1)); n = V3(math.cos(th) * math.sin(ph), math.sin(th) * math.sin(ph), math.cos(ph)); e = 1 + .16 * noise.noise(Vector(tuple(n * 2.1 + sd + i))); p = c + n * V3(r, r, h) * e * Rn.uniform(.86, 1.05)
        if p[2] < .03 or any(j != i and (((p - q) / V3(s, s, g)) ** 2).sum() < .62 for j, (q, s, g) in enumerate(B)): continue
        cnt += 1; d = nrm(n * Rn.uniform(.4, 1.) + V3(Rn.gauss(0, .55), Rn.gauss(0, .55), Rn.gauss(.18, .35))); lit = np.clip(.20 + .42 * n[2] + .30 * (p[2] / H) + Rn.gauss(0, .12), 0, 1); q = L0 * Rn.uniform(.7, 1.25); leaf(LV, p, d, n + V3(Rn.gauss(0, .35), Rn.gauss(0, .35), .25), q, q * Rn.uniform(.20, .27), lit)
        if Rn.random() < .06: leaf(LV, p + n * .05, nrm(n + V3(Rn.gauss(0, .3), Rn.gauss(0, .3), .5)), n + V3(.3, .2, 0), q * .9, q * .2, min(1, lit + .25)); pole(A['Twig'], p - n * .06, p + n * .05, .0028, sides=4, wob=0, seg=9)
    for _ in range(nf):
        i = Rn.choices(range(lobes), wt)[0]; c, r, h = B[i]; th, ph = Rn.uniform(0, 6.2832), math.acos(Rn.uniform(.0, 1)); n = V3(math.cos(th) * math.sin(ph), math.sin(th) * math.sin(ph), math.cos(ph)); p = c + n * V3(r, r, h) * Rn.uniform(1.04, 1.14)
        if any(j != i and (((p - q) / V3(s, s, g)) ** 2).sum() < 1 for j, (q, s, g) in enumerate(B)): continue
        u = nrm(n + V3(Rn.gauss(0, .3), Rn.gauss(0, .3), .5)); s = nrm(np.cross(u, V3(1, .3, .1))); t = np.cross(u, s)
        if flower == 'White':
            q = Rn.uniform(.026, .036); [leaf(FV, p + (s * math.cos(g) + t * math.sin(g)) * .006, (s * math.cos(g) + t * math.sin(g)) + u * .22, u, q, q * .26, Rn.uniform(.2, 1), .1, .1) for g in np.arange(8) / 8 * 6.283]; lathe(A['Yolk'], p - V3(0, 0, .002), [(.009, 0), (.008, .006), (0, .009)], 8)
        else:
            for _ in range(8): e = V3(Rn.gauss(0, .020), Rn.gauss(0, .020), Rn.gauss(0, .018)); [leaf(FV, p + e, (s * math.cos(g) + t * math.sin(g)) + u * .5, u, .015, .0065, Rn.uniform(0, 1), .1, 0) for g in np.arange(5) / 5 * 6.283]
    put(A['Leaf'], LV); put(A[flower or 'White'], FV)


for k in range(4): bush('BSg%d' % k, Rn.uniform(.62, .95), Rn.uniform(.75, 1.15), Rn.randint(5, 7), 3300, .082, LA if k % 2 else LB)
for k in range(3): bush('BSw%d' % k, Rn.uniform(.55, .80), Rn.uniform(.60, .90), Rn.randint(5, 6), 2900, .074, LA, 'White', 95)
for k in range(2): bush('BSp%d' % k, Rn.uniform(.55, .75), Rn.uniform(.65, .95), Rn.randint(5, 6), 2600, .066, LB, 'Pink', 120)
for k in range(3): bush('BSl%d' % k, Rn.uniform(.34, .48), Rn.uniform(.26, .38), Rn.randint(4, 5), 1200, .058, LB if k % 2 else LA, 'White', 16 if k == 1 else 0)
c = bpy.data.collections.new('A2_BUSH'); bpy.context.scene.collection.children.link(c)
for n, A in PR:
    for a in A: a.obj(c)
print('HK A2_BUSH', {n: sum(a.n for a in A) for n, A in PR}, flush=True); bpy.ops.wm.save_as_mainfile(filepath=AD + 'A2_BUSH.blend')
if 'shot' in sys.argv:
    X = 0
    for i, (n, A) in enumerate(PR):
        for o in c.objects:
            if o.name.startswith(n + '_'): o.location = (i % 6 * 2.1, i // 6 * 2.4, 0)
    hk.HD = AD; hk.studio([('bush_all', (5.2, -6.4, 2.3), (5.2, 1.0, .35), 26, (1500, 700)), ('bush_near', (9.3, -2.6, 1.3), (9.6, .3, .45), 30, (1500, 700))])
