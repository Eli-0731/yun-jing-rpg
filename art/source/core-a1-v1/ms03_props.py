# MS03 市集道具（12/18）：油紙傘地攤兩款、茶桌、招子旗竿、燈籠彩旗繩。沿用 ms02_stall.py 的工具和材質
#   python bl.py stall/ms03.log -b --factory-startup -P ms03_props.py -- <tag>
import bpy, sys, math
_A = 'D:/chengtian/4-素材與快取/a1-scene/'; _s = open(_A + 'ms02_stall.py', encoding='utf-8').read()
assert "'food']; KI" in _s
_s = _s.replace("'food']; KI", "'food', 'prop']; KI"); TAG0 = sys.argv[-1]; sys.argv = sys.argv[:sys.argv.index('--') + 1] + [TAG0, 'kind=prop']
_c = lambda a, b: _s[_s.index(a):_s.index(b)]
exec(compile(_s[:_s.index("for x in (-W, W): bamboo((x, -D, 0)")], 'ms02_a', 'exec')); exec(compile("TF, TB = -D - .14, D - .16\n" + _c("# ---------- 竹編", "root = bpy.data.objects.new("), 'ms02_b', 'exec'))
_mk = _c("def mk(name, b, mat):", "for k, b in B.items(): mk("); exec(compile(_mk, 'ms02_c', 'exec'))
def oil(n, c0, c1, ring):      # 油紙：半透光、一圈深色邊、舊水漬
    m, N, L, b, s, nz, bump, uv = base(n); f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', nz(3, 8), .7), mth(N, L, 'MULTIPLY', nz(40, 4), .3)); c = ramp(N, L, f, [(.34, c0), (.6, c1)]); r = s[1]; bd_ = mth(N, L, 'MULTIPLY', mth(N, L, 'GREATER_THAN', r, .70), mth(N, L, 'LESS_THAN', r, .80)); c = mixc(N, L, mth(N, L, 'MULTIPLY', bd_, .85), c, ring); c = mixc(N, L, mth(N, L, 'MULTIPLY', mth(N, L, 'LESS_THAN', r, .16), .85), c, ring); L.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .38
    t = N.new('ShaderNodeBsdfTranslucent'); L.new(c, t.inputs[0]); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .38; o = next(x for x in N if x.type == 'OUTPUT_MATERIAL'); L.new(b.outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); bump(nz(60, 4), .2, .002); return m
MT.update(OilA=oil('OilA', (.30, .135, .030), (.56, .31, .085), (.20, .030, .018)), OilB=oil('OilB', (.20, .030, .018), (.40, .080, .045), (.60, .46, .24)), Mat=m_cloth('Mat', [(.3, (.22, .155, .070)), (.55, (.40, .30, .155)), (.75, (.52, .42, .25))], None, 38), Ink=simple('Ink', [(.3, (.02, .018, .016)), (.7, (.05, .045, .04))], .9), Stone=simple('Stone', [(.3, (.050, .046, .040)), (.7, (.125, .117, .102))], .9))
OB = []
def done(name):      # 把目前累積的網格收成一組
    global root, tot
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); tot = 0
    for k, b in B.items(): mk(name + '_' + k, b, MT[k])
    for x, y, z, s_, kw_ in FP:
        ks_ = [k for k in sorted(FL_) if kw_ in k] or sorted(FL_); i = len(OB); OB.append(0)
        for o in FL_[ks_[i % len(ks_)]]: q = bpy.data.objects.new(name + '_Flower', o.data); sc.collection.objects.link(q); q.parent = root; q.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(i * 1.3, 4, 'Z') @ Matrix.Scale(.5 * s_ ** .5, 4) @ o.matrix_basis
    print('PROP', name, tot, flush=True); B.clear(); FP.clear()
with bpy.data.libraries.load(_A + 'zones/ZN10_Flowers_v002.blend') as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith('QP01')]
FL_ = {}
for o in d_.objects:
    if o and o.type == 'MESH' and o.parent: FL_.setdefault(o.parent.name, []).append(o)
def umbrella(c, h, r, k, tl, az):      # 大油紙傘：28 根竹骨、傘面在骨間微微凹、下面有撐骨
    c = Ve(c); M_ = Matrix.Rotation(az, 3, 'Z') @ Matrix.Rotation(tl, 3, 'X'); X = lambda v: c + M_ @ Ve(v); n = 28; rise = r * .36
    bamboo(X((0, 0, -.05)), X((0, 0, h + .10)), .030); b = bd(k); b0 = len(b['V']); nr, na = 12, n * 4
    def S(t, a): w = 1 - .018 * t * (1 - abs(math.cos(a * n / 2))); return Ve((r * t * w * math.cos(a), r * t * w * math.sin(a), h - rise * t ** 1.25 - .030 * t * (1 - abs(math.cos(a * n / 2)))))
    for i in range(nr + 1):
        for j in range(na): t = max(.03, i / nr); a = 2 * PI * j / na; b['V'].append(X(S(t, a))); b['C'].append((.5, i / nr, 0)); b['T'].append((a * t, t))
    b['F'] += [(b0 + i * na + j, b0 + i * na + (j + 1) % na, b0 + (i + 1) * na + (j + 1) % na, b0 + (i + 1) * na + j) for i in range(nr) for j in range(na)]
    for q in range(n):
        a = 2 * PI * q / n; tube('Bamboo', [X(S(t, a) - Ve((0, 0, .010))) for t in (.04, .25, .5, .75, 1.015)], [.007, .008, .008, .007, .006], 5); m_ = S(.52, a); tube('Bamboo', [X(m_ - Ve((0, 0, .012))), X((.045 * math.cos(a), .045 * math.sin(a), h - rise * .95 - .10))], .0055, 5)
    for z in (h - rise * .95 - .10, h - .03): lathe('Bamboo', [(.028, -.035), (.052, -.03), (.056, 0), (.05, .03), (.028, .035)], X((0, 0, z)), 20, M=M_)
    lathe('Ink', [(.001, .075), (.03, .065), (.055, .035), (.085, .0)], X((0, 0, h)), 20, M=M_)
def mat(x0, y0, x1, y1):      # 草蓆：邊緣微翹、包布邊
    b = bd('Mat'); b0 = len(b['V']); nu, nv = 40, 28
    for i in range(nu + 1):
        for j in range(nv + 1): u, v = i / nu, j / nv; e = min(u, 1 - u, v, 1 - v); b['V'].append(Ve((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, .020 + .010 * noise.noise(Ve((u * 5, v * 4, 1))) + .036 * max(0, .05 - e) / .05 * abs(noise.noise(Ve((u * 3, v * 3, 7))))))); b['C'].append((.5, v, 0)); b['T'].append((u * (x1 - x0), v * (y1 - y0)))
    b['F'] += [(b0 + i * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j + 1, b0 + i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    E = [Ve((x0, y0, .026)), Ve((x1, y0, .026)), Ve((x1, y1, .026)), Ve((x0, y1, .026)), Ve((x0, y0, .026))]; [tube('IndigoP', [p.lerp(q, t / 12) for t in range(13)], .011, 6) for p, q in zip(E, E[1:])]
def stool(x, y, h=.40, r=.17):
    lathe('Bamboo', [(.001, h), (r * .9, h), (r, h - .008), (r, h - .035), (r * .9, h - .042), (.001, h - .040)], (x, y, 0), 28); p0 = U(0, 1)
    for q in range(4): a = q * PI / 2 + p0; bamboo((x + r * 1.1 * math.cos(a), y + r * 1.1 * math.sin(a), 0), (x + r * .72 * math.cos(a), y + r * .72 * math.sin(a), h - .03), .017, bow=.001)
    P = [Ve((x + r * math.cos(a), y + r * math.sin(a), h * .42)) for a in [p0 + q * PI / 2 for q in range(5)]]; [tube('Bamboo', [a, b_], .011, 8) for a, b_ in zip(P, P[1:])]
def table(x, y, w, h):
    for sx in (-1, 1):
        for sy in (-1, 1): bamboo((x + sx * w * .44, y + sy * w * .44, 0), (x + sx * w * .42, y + sy * w * .42, h - .03), .030); loops((x + sx * w * .42, y + sy * w * .42, h - .09), (0, 0, 1), .034, .034, 4)
    for z in (h - .055, h * .35):
        for s in (-1, 1): bamboo((x - w * .5, y + s * w * .42, z), (x + w * .5, y + s * w * .42, z), .022); bamboo((x + s * w * .42, y - w * .5, z - .03), (x + s * w * .42, y + w * .5, z - .03), .022)
    n = int(w / .038); [bamboo((x - w * .52 + U(-.01, .01), y - w * .5 + w * (i + .5) / n, h - .018), (x + w * .52 + U(-.01, .01), y - w * .5 + w * (i + .5) / n, h - .018), .0185, bow=.001) for i in range(n)]
def tea(x, y, h, k, rot): teapot((x, y, h), .95, k, rot); [pot(BOWL, (x + .25 * math.cos(a), y + .25 * math.sin(a), h), .62, 'WhiteG') for a in (.4, 1.9, 3.3, 5.)]
# ---------- 1 傘下地攤（山貨） ----------
mat(-1.25, -.85, 1.25, .75); umbrella((.30, .55, 0), 2.45, 1.65, 'OilA', math.radians(-11), math.radians(8))
c = Ve((-.80, -.42, .03)); basket(c, tray(.34, .10), 42, 10, .0056, tint=.45); dome('Chili', c + Ve((0, 0, .055)), .305, .08, .4); heap(c + Ve((0, 0, .062)), .28, .08, 330, chl(.065, .095))
c = Ve((-.08, -.46, .03)); basket(c, tray(.30, .095), 38, 10, .0054, tint=.7); dome('Slice', c + Ve((0, 0, .05)), .27, .065, .3); heap(c + Ve((0, 0, .058)), .25, .068, 230, slice_)
c = Ve((.58, -.44, .03)); basket(c, tray(.29, .09), 36, 9, .0054, tint=.35); dome('WickerIn', c + Ve((0, 0, .046)), .26, .06); heap(c + Ve((0, 0, .052)), .245, .075, 170, shroom)
c = Ve((-.85, .28, .03)); basket(c, rnd(.21, .24), 34, 11, .0064, tint=.6); dome('BeanY', c + Ve((0, 0, .19)), .19, .05); heap(c + Ve((0, 0, .195)), .18, .05, 520, bean('BeanY', .0075))
c = Ve((-.36, .30, .03)); basket(c, rnd(.18, .20), 32, 10, .0062, tint=.3); dome('WickerIn', c + Ve((0, 0, .14)), .165, .05); heap(c + Ve((0, 0, .16)), .145, .06, 60, lambda p, n: garlic(p + n * .012, lie(n), U(.9, 1.15)))
for x, y, s in ((.92, .10, 1.2), (1.02, -.28, .9)): pumpkin((x, y, .03), s)
jar((1.45, .35, 0), .85, 'GlazeB', J); stool(.55, .72, .34); hat((-1.48, .15, .02), .23); done('MS03_UmbrellaGoods')
# ---------- 2 傘下地攤（花） ----------
mat(-1.15, -.75, 1.15, .70); umbrella((-.25, .50, 0), 2.35, 1.55, 'OilB', math.radians(-13), math.radians(-10)); kw = ['Purple', 'Ball', 'Pink', 'Yellow', 'Purple', 'Ball', 'Pink']
for i, (x, y, s) in enumerate(((-.90, -.45, 1.3), (-.48, -.50, 1.0), (-.06, -.45, 1.25), (.40, -.50, 1.05), (.85, -.42, 1.35), (-.85, .05, 1.1), (.90, .10, 1.2))): fpot(x, y, .025, s, kw[i], ['Clay', 'GlazeO', 'Clay', 'Celadon'][i % 4])
c = Ve((.30, .05, .03)); basket(c, rnd(.24, .28), 38, 12, .0066, tint=.6); handle(c + Ve((0, 0, .26)), .24, .28, .010); dome('Soil', c + Ve((0, 0, .18)), .22, .03); FP += [(.30 + .10 * math.cos(a), .05 + .10 * math.sin(a), .20, 1.5, kw[q]) for q, a in enumerate((0, 1.5, 3., 4.6))]
pot(URN, (1.42, .20, 0), .9, 'GlazeO'); stool(-.62, .62, .34); done('MS03_UmbrellaFlowers')
# ---------- 3 傘下茶桌、4 茶桌 ----------
for nm, um in (('MS03_TeaUmbrella', 1), ('MS03_TeaTable', 0)):
    table(0, 0, .95, .70); tea(.05, .02, .70, 'Clay' if um else 'GlazeB', U(0, 6))
    for x, y in ((-.80, .05), (.78, -.10), (.05, -.82), (-.08, .80)): stool(x + U(-.05, .05), y + U(-.05, .05))
    if um: umbrella((.40, .62, 0), 2.60, 1.75, 'OilA', math.radians(-9), math.radians(30)); pot(PLATE, (-.26, -.24, .70), 1.0, 'WhiteG'); [bun((-.26 + .05 * math.cos(a), -.24 + .05 * math.sin(a), .722)) for a in (0, 2.1, 4.2)]
    else: steamer((-.26, -.22, .70), .13, 2); pot(PLATE, (.28, .30, .70), .8, 'Celadon')
    done(nm)
# ---------- 5 招子：竹竿挑一面長布，下緣剪成燕尾 ----------
for nm, k, e in (('MS03_FlagIndigo', 'Indigo', 'Hemp'), ('MS03_FlagMadder', 'Madder', 'Ochre'), ('MS03_FlagOchre', 'Ochre', 'Madder')):
    bamboo((0, 0, 0), (.03, 0, 3.9), .040); bamboo((-.10, 0, 3.62), (.80, 0, 3.68), .020); cross((.026, 0, 3.625), .045, .05)
    for k_, x0, w_, dy in ((k, .12, .50, 0), (e, .09, .56, .006)):
        b = bd(k_); b0 = len(b['V']); nu, nv = 18, 60; L_ = 1.62
        for i in range(nu + 1):
            for j in range(nv + 1): u, v = i / nu, j / nv; cut = .26 * (1 - abs(u * 2 - 1)); z = v * (L_ - cut * (v ** 3) + (.04 if dy else 0)); b['V'].append(Ve((x0 + w_ * u + .05 * v * v * math.sin(v * 3), dy + .075 * v * math.sin(v * 4.5 + u * 2.2) + .02 * math.sin(u * 9) * v, 3.65 - z))); b['C'].append((.5, v, 0)); b['T'].append((u * w_, z))
        b['F'] += [(b0 + i * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j + 1, b0 + i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    for q in range(5): loops((.16 + .105 * q, 0, 3.655), (1, 0, 0), .026, .026, 2, .004, .008)
    for q in range(9): a = q * .7; blob('Stone', (.13 * math.cos(a), .13 * math.sin(a), .03), (.07, .055, .05), rmat(), None, 10, 6)
    done(nm)
# ---------- 6 燈籠彩旗繩：世界座標，從廣場邊的竹竿拉到老樟樹（尾端埋進樹幹） ----------
def lamp(p, s):
    h0 = globals()['hang']; globals()['hang'] = lambda x: (tube('Rope', [p, p - Ve((0, 0, .06))], .004, 5), p - Ve((0, 0, .05)))[1]; lantern(0, s); globals()['hang'] = h0
cs = ['IndigoP', 'Ochre', 'Madder', 'Hemp', 'TeaG']
def flag(p, d, k):      # 小三角旗，隨風歪一點
    b = bd(k); b0 = len(b['V']); sw = U(-.10, .10); n_ = Ve((-d.y, d.x, 0)); q = Ve((d.x, d.y, 0)); w, h = .17, U(.34, .40)
    for i in range(7):
        t = i / 6
        for j in range(5): u = j / 4 * 2 - 1; b['V'].append(p + d * u * w * (1 - t) + Ve((0, 0, -h * t - .01)) + n_ * (sw * t * t + .03 * math.sin(t * 5 + u * 2) * t)); b['C'].append((.5, t, 0)); b['T'].append((u * w, t * h))
    b['F'] += [(b0 + i * 5 + j, b0 + i * 5 + j + 1, b0 + i * 5 + j + 6, b0 + i * 5 + j + 5) for i in range(6) for j in range(4)]
PL = [(-7.6, -25.9), (7.6, -26.1), (17.9, 2.4), (6.2, 16.2), (-10.4, 13.2), (-15.6, -7.0)]; HP = 5.0
for x, y in PL: bamboo((x, y, -.35), (x + U(-.04, .04), y + U(-.04, .04), HP + .25), .058); loops((x, y, HP), (0, 0, 1), .060, .060, 6); [blob('Stone', (x + .16 * math.cos(a), y + .16 * math.sin(a), .05), (.10, .08, .08), rmat(), None, 10, 6) for a in (0, .9, 1.8, 2.7, 3.6, 4.5, 5.4)]
def line(a, b_, sag, big, r_min=4.6):
    a, b_ = Ve(a), Ve(b_); L_ = (b_ - a).length; f = lambda t: a.lerp(b_, t) - Ve((0, 0, sag * 4 * t * (1 - t))); tube('Rope', [f(i / 60) for i in range(61)], .011, 6); n = int(L_ / .46)
    for i in range(1, n):
        t = i / n; p = f(t); d = (f(t + .01) - f(t - .01)).normalized()
        if math.hypot(p.x, p.y) < r_min: continue
        if big and i % 5 == 2: lamp(p, 1.5)
        else: flag(p, d, cs[(i + int(a.x)) % 5])
for x, y in PL: r = math.hypot(x, y); line((x, y, HP), (x / r * 1.6, y / r * 1.6, 8.2), .95, True)
line((*PL[0], HP - .1), (*PL[1], HP - .1), .75, True, 0); done('MS03_Lines')
bpy.ops.wm.save_as_mainfile(filepath=OUT + f'MS03_Props_{TAG0}.blend', compress=True)
# ---------- 檢查圖 ----------
i = 0
for o in list(sc.objects):
    if o.type == 'EMPTY' and o.name.startswith('MS03') and o.name != 'MS03_Lines': o.location = ((i % 4) * 3.9, -(i // 4) * 4.2, 0); i += 1
    if o.name.startswith('MS03_Lines'): o.hide_render = True
t_ = _s[_s.index("me = bpy.data.meshes.new('floor')"):_s.index("for nm, loc, tgt, ln in")].replace('48 if QUICK else 160', '64'); exec(compile(t_, 'ms02_r', 'exec')); sc.render.resolution_x, sc.render.resolution_y = 1500, 900
for nm, loc, tgt, ln in (('a', (4.2, -11.5, 4.2), (5.9, -1.2, .9), 34), ('b', (1.3, -4.2, 1.75), (1.6, 0, .9), 26)):
    cd = bpy.data.cameras.new(nm); cd.lens = ln; c = bpy.data.objects.new(nm, cd); sc.collection.objects.link(c); c.location = loc; c.rotation_euler = (Ve(tgt) - Ve(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c; sc.render.filepath = OUT + f'ms03_{TAG0}_{nm}.png'; bpy.ops.render.render(write_still=True); print('SHOT', nm, flush=True)
