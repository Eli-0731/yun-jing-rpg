# 12/15 QR05 竹籠石（核心組接手）：竹篾編成六角孔的長籠，裡面塞滿溪石，疊在溪岸邊護岸
#   blender -b --factory-startup -P zn05_gabion.py -- <tag> [save] [norender]
#   規格（A-104h）：長 1.5–3 m、直徑 0.5–0.8 m；三種長度、一個編到一半、三籠疊成護岸；舊的發黑長苔
#   編法：三向編（kagome）＝一組環篾＋兩組 ±30° 螺旋篾，交出六角孔；籠子裝滿石頭會往下塌，斷面壓扁成橢圓
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
TX = 'D:/chengtian/tooling/textures/'; ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
R = random.Random(1216)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
S = .135                 # 同一組篾的間距（六角孔大約 13 cm）
SW, ST = .03, .005       # 篾寬、篾厚
SQ = .84                 # 斷面壓扁（高／寬）


def link(o):
    sc.collection.objects.link(o); return o


def nodes(m):
    m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); return nt, b


def mixc(nt, a, b_, mode='MULTIPLY', fac=1.0):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    if isinstance(fac, float): m.inputs['Factor'].default_value = fac
    else: nt.links.new(fac, m.inputs['Factor'])
    ci = [i for i in m.inputs if i.type == 'RGBA']
    for k, v in enumerate((a, b_)):
        if isinstance(v, tuple): ci[k].default_value = (*v, 1)
        else: nt.links.new(v, ci[k])
    return next(o for o in m.outputs if o.type == 'RGBA')


# ---------------- 材質 ----------------
def mat_bamboo(old):
    """竹篾：外皮那面帶光澤、順著長度有細纖維紋；新的是乾黃帶一點青，舊的泡過水發黑發灰、長苔"""
    m = bpy.data.materials.new('ZN05_BambooStrip' + ('_Old' if old else '')); nt, b = nodes(m); L = nt.links
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.0, 60.0, 1); L.new(uv.outputs['UV'], mp.inputs['Vector'])
    fib = nt.nodes.new('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value = 2.0; fib.inputs['Detail'].default_value = 8; L.new(mp.outputs['Vector'], fib.inputs['Vector'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    big = nt.nodes.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 1.6; big.inputs['Detail'].default_value = 3; L.new(tc.outputs['Object'], big.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); L.new(fib.outputs['Fac'], ramp.inputs['Fac'])
    if old:
        ramp.color_ramp.elements[0].color = (.06, .045, .03, 1); ramp.color_ramp.elements[1].color = (.16, .13, .095, 1)
    else:
        ramp.color_ramp.elements[0].color = (.17, .125, .055, 1); ramp.color_ramp.elements[1].color = (.33, .26, .12, 1)
    col = ramp.outputs['Color']
    # 大塊色差：有的篾曬得白一點、有的帶青
    tint = nt.nodes.new('ShaderNodeValToRGB'); L.new(big.outputs['Fac'], tint.inputs['Fac'])
    if old:
        tint.color_ramp.elements[0].color = (.8, .78, .72, 1); tint.color_ramp.elements[1].color = (1.15, 1.1, 1.0, 1)
    else:
        tint.color_ramp.elements[0].color = (.8, .9, .62, 1); tint.color_ramp.elements[1].color = (1.12, 1.05, .95, 1)
    col = mixc(nt, col, tint.outputs['Color'])
    if old:   # 苔：下半部和朝上的地方，一塊塊
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs['Vector'])
        mz = nt.nodes.new('ShaderNodeTexNoise'); mz.inputs['Scale'].default_value = 4; mz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], mz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .56; mr.inputs['From Max'].default_value = .68; L.new(mz.outputs['Fac'], mr.inputs['Value'])
        col = mixc(nt, col, (.035, .045, .015), 'MIX', mr.outputs['Result'])
    L.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .75 if old else .48
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .25; L.new(fib.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_stone(old):
    """溪石：Granite002B 掃描花崗岩，顏色往暖灰偏；舊籠的石頭沾泥、長苔"""
    m = bpy.data.materials.new('ZN05_CreekStone' + ('_Old' if old else '')); nt, b = nodes(m); L = nt.links
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / .6,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector']); P = TX + 'Granite002B/Granite002B_2K-JPG_'
    def img(suf, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P + suf, check_existing=True); t.image.colorspace_settings.name = cs
        t.projection = 'BOX'; t.projection_blend = .3; L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    c = img('Color.jpg', 'sRGB'); nm_ = img('NormalGL.jpg', 'Non-Color')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tone'      # 每顆石頭不同色
    tr = nt.nodes.new('ShaderNodeValToRGB'); L.new(at.outputs['Fac'], tr.inputs['Fac'])
    tr.color_ramp.elements[0].color = (.36, .33, .29, 1); tr.color_ramp.elements[1].color = (.52, .47, .40, 1)
    col = mixc(nt, c.outputs['Color'], tr.outputs['Color'])
    if old:
        mz = nt.nodes.new('ShaderNodeTexNoise'); mz.inputs['Scale'].default_value = 5; mz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], mz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .55; mr.inputs['From Max'].default_value = .65; L.new(mz.outputs['Fac'], mr.inputs['Value'])
        col = mixc(nt, col, (.55, .5, .42))
        col = mixc(nt, col, (.035, .05, .015), 'MIX', mr.outputs['Result'])
    L.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    L.new(nm_.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


# ---------------- 籠子 ----------------
class MB:
    def __init__(s): s.v, s.f, s.uv = [], [], []
    def ribbon(s, pts, nrm, w=SW, t=ST, u0=0.0):
        """沿點列做一條扁篾：nrm＝每點的外法線（篾面朝外）"""
        n = len(pts); base = len(s.v); u = u0
        for i in range(n):
            p = pts[i]; N = nrm[i]
            T = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            B = N.cross(T).normalized()
            for (a, c) in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
                s.v.append(p + B * (a * w / 2) + N * (c * t / 2))
            if i: u += (pts[i] - pts[i - 1]).length
            s.uv.append(u)
        for i in range(n - 1):
            a, b = base + 4 * i, base + 4 * (i + 1)
            for k in range(4):
                s.f.append(((a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k), k))
    def build(s, name, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in s.v], [], [f for f, _ in s.f]); me.update()
        uvl = me.uv_layers.new(name='UV')
        vv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for pi, p in enumerate(me.polygons):
            for li, vi in zip(p.loop_indices, p.vertices):
                ring = vi // 4; k = vi % 4
                uvl.data[li].uv = (s.uv[ring] / .5, (k in (1, 2)) * 1.0)
            p.use_smooth = False
        me.materials.append(mat); return link(bpy.data.objects.new(name, me))


def surf(x, th, Rr, Lc, pinch=True):
    """籠面上的點：x 沿軸、th 繞軸角度；兩端 15 cm 收口；斷面壓扁，底部貼地"""
    k = 1.0
    if pinch:
        e = min(x, Lc - x)
        if e < .26: k = .38 + .62 * (e / .26) ** .5
    r = Rr * k
    return Vector((x, r * math.sin(th), r * math.cos(th) * SQ)), Vector((0, math.sin(th), math.cos(th) * (1 / SQ))).normalized()


def cage(name, Lc, Rr, mat, done=1.0, seed=0):
    """三向編：環篾（垂直軸）＋兩組 ±30° 螺旋篾；done<1 → 只編到這個比例，螺旋篾末端散開翹起"""
    rr = random.Random(seed); mb = MB(); Lw = Lc * done
    circ = 2 * math.pi * Rr
    def wob(a): return ST * 1.1 * math.sin(a)
    # 環篾
    nr = max(2, round(Lc / S))
    for j in range(nr + 1):
        x = j * Lc / nr
        if x > Lw + .01: break
        m_ = 44; pts = []; ns = []
        for i in range(m_ + 1):
            th = 2 * math.pi * i / m_; p, n = surf(x, th, Rr, Lc); off = wob(th * circ / S * math.pi * .5 + j * 1.7)
            pts.append(p + n * off); ns.append(n)
        mb.ribbon(pts, ns)
    # 螺旋篾 ±30°（離軸 30° → 跟環篾 60°）
    al = math.radians(30)
    nh = max(4, round(circ * math.cos(al) / S))
    for sgn in (1, -1):
        for h in range(nh):
            th0 = 2 * math.pi * h / nh + (math.pi / nh if sgn < 0 else 0)
            pts = []; ns = []; step = .025; x = 0.0; lift = rr.uniform(-.3, .8); spread = rr.uniform(.3, .6)
            while x <= Lc + 1e-6:
                th = th0 + sgn * x * math.tan(al) / Rr
                if x <= Lw:
                    p, n = surf(x, th, Rr, Lc); off = wob(x / S * math.pi * 2.0 + h * 2.1 + (1.5 if sgn < 0 else 0))
                    pts.append(p + n * off); ns.append(n)
                else:   # 沒編到的部分：篾往外散開、慢慢翹起
                    d = x - Lw; p, n = surf(Lw, th0 + sgn * Lw * math.tan(al) / Rr, Rr, Lc, pinch=False)
                    sp = Vector((1, 0, 0)) * d * .8 + n * (d * spread + d * d * 1.6) + Vector((0, 0, d * .15 * lift))
                    if p.z + sp.z < -Rr * SQ + .02: sp.z = -Rr * SQ + .02 - p.z
                    pts.append(p + sp); ns.append(n)
                    if d > .22 + .25 * rr.random(): break
                x += step
            if len(pts) > 1: mb.ribbon(pts, ns)
    # 兩端收口：輻射篾（只在編好的那端）
    for x_end, ok in ():
        if not ok: continue
        for i in range(10):
            th = 2 * math.pi * i / 10 + .2; pts = []; ns = []
            for k in range(9):
                f = 1 - k / 8.0; p, _ = surf(x_end, th, Rr, Lc); c = Vector((x_end, 0, 0))
                q = c + (p - c) * (.18 + .82 * f); q.x += (-1 if x_end == 0 else 1) * .03 * (1 - f)
                pts.append(q); ns.append(Vector((-1 if x_end == 0 else 1, 0, 0)))
            mb.ribbon(pts, ns, w=SW * .9)
    o = mb.build(name, mat); o.location.z = Rr * SQ; return o


def stones(name, Lc, Rr, mat, fill_to=1.0, seed=0, n_try=16000):
    """籠子裡塞石頭：圓滑溪石 7–15 cm，在壓扁的圓柱裡丟針式擺放；靠籠壁的那層看得到"""
    rr = random.Random(seed); bm = bmesh.new(); tone = []; placed = []
    for _ in range(n_try):
        r = rr.uniform(.06, .14); x = rr.uniform(r * .6, Lc * fill_to - r * .6)
        e = min(x, Lc - x); k = .38 + .62 * (min(e, .26) / .26) ** .5
        ri = Rr * k - r * .75
        if ri <= 0: continue
        a = rr.uniform(0, 2 * math.pi); rad = math.sqrt(rr.random()) * ri
        if rr.random() < .6: rad = ri * rr.uniform(.85, 1.0)          # 外層多放（看得到的那層）
        c = Vector((x, rad * math.sin(a), rad * math.cos(a) * SQ))
        if any((c - q).length < (r + rq) * .72 for q, rq in placed): continue
        placed.append((c, r))
    for c, r in placed:
        t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=2, radius=1)
        sx, sy, sz = r * rr.uniform(1.0, 1.35), r * rr.uniform(.8, 1.05), r * rr.uniform(.6, .85)
        o_ = Vector((rr.random() * 50, rr.random() * 50, rr.random() * 50)); Mrot = Matrix.Rotation(rr.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(rr.uniform(-.4, .4), 3, 'X')
        for v in t.verts:
            p = v.co.copy(); p = Vector((p.x * sx, p.y * sy, p.z * sz)); p *= 1 + .1 * noise.noise(v.co * 1.4 + o_)
            v.co = Mrot @ p + c
        me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); n0 = len(bm.verts); bm.from_mesh(me); bpy.data.meshes.remove(me)
        tone.extend([rr.random()] * (len(bm.verts) - n0))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    a = me.attributes.new('tone', 'FLOAT', 'POINT')
    for i, v in enumerate(tone): a.data[i].value = v
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); o.location.z = Rr * SQ
    print('STONES', name, len(placed)); return o


def gabion(name, Lc, Rr, old, done=1.0, seed=0):
    root = link(bpy.data.objects.new(name, None))
    c = cage(name + '_Cage', Lc, Rr, MBO if old else MBF, done, seed)
    s = stones(name + '_Stones', Lc, Rr, MSO if old else MSF, .999 if done >= 1 else max(0, done - .1), seed)
    for o in (c, s): o.parent = root
    return root


MBF, MBO = mat_bamboo(False), mat_bamboo(True)
MSF, MSO = mat_stone(False), mat_stone(True)
items = []
g = gabion('QR05a_Cage_L15', 1.5, .27, False, seed=1); g.location = (0, 0, 0); items.append(g)
g = gabion('QR05b_Cage_L22', 2.2, .33, False, seed=2); g.location = (0, 1.3, 0); items.append(g)
g = gabion('QR05c_Cage_L30', 3.0, .38, False, seed=3); g.location = (0, 2.8, 0); items.append(g)
g = gabion('QR05d_Cage_HalfWoven', 2.2, .33, False, done=.55, seed=4); g.location = (0, -1.4, 0); items.append(g)
g = gabion('QR05e_Cage_Old_L22', 2.2, .33, True, seed=5); g.location = (3.6, -1.4, 0); g.rotation_euler.z = .04; items.append(g)
# 三籠疊成護岸：下面兩個，上面一個卡在中間；舊的
st = link(bpy.data.objects.new('QR05f_Stack3_Old', None)); st.location = (3.6, 1.6, 0)
Rr = .33; dy = 2 * Rr * .93
for k, (y, z, rz) in enumerate(((-dy / 2, 0, .02), (dy / 2, 0, -.03), (0, Rr * SQ * 1.55, .01))):
    g = gabion(f'QR05f_Stack3_{k}', 2.6, Rr, True, seed=10 + k); g.parent = st; g.location = (R.uniform(-.06, .06), y, z); g.rotation_euler.z = rz

# ---------------- 預覽場景 ----------------
if 'save' not in AV or 'norender' not in AV:
    gm = bpy.data.materials.new('PREVIEW_Ground'); nt, b = nodes(gm); b.inputs['Base Color'].default_value = (.17, .14, .1, 1); b.inputs['Roughness'].default_value = .95
    bpy.ops.mesh.primitive_plane_add(size=30, location=(2, 1, 0)); pl = bpy.context.object; pl.name = 'PREVIEW_Ground'; pl.data.materials.append(gm)
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = link(bpy.data.objects.new('Sun', sun))
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
try: sc.render.engine = 'CYCLES'
except TypeError: pass
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x_ in pf.devices: x_.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX'
if 'save' in AV:
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN05_Gabion_{TAG}.blend', compress=True)
if 'norender' not in AV:
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    shots = {'A': ((8.5, -6.5, 3.4), (2.0, .6, .3), 30),           # 全部
             'B': ((1.6, -3.2, .9), (1.1, -1.2, .3), 35),          # 近看編到一半那個＋六角孔
             'C': ((7.2, 3.6, 1.3), (3.6, 1.5, .5), 32)}           # 舊的三籠護岸
    for k, (loc, tg, ln) in shots.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn05_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN05 DONE')
