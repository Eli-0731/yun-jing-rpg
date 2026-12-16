# 12/16 QB02 爬牆藤（核心組接手，12/15 從 Josh 包拿回來）
#   規格（12/04 B 包）：先長藤再長葉；老藤牆腳 2–4 cm 粗、貼牆分枝越上越細；葉大小差兩倍、新葉嫩老葉深、朝外微張；
#   主線附近密、邊緣稀、透出牆；背面平貼 y＝0 的牆，往 −Y 長，最厚 0.35 m；可左右鏡射。
#   QB02a_WallVine   整面牆 3 × 3 m，繞過窗（窗洞 x 0.2..1.2、z 1.0..2.0）
#   QB02c_EaveVine   簷下橫長往下垂，寬 2.6 m、垂 0.6–1 m（原點在簷下牆頂）
#   QB02d_FlowerVine 開花藤 2.5 × 2 m，粉紫花一團團
#   葉子：ambientCG LeafSet017 掃描常春藤（CC0），跟村子屋牆上用的同一套
#   blender -b --factory-startup -P zn19_vines.py -- <tag> [save] [norender]
import bpy, bmesh, sys, math, random
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
OUT = Vector((0, -1, 0))

# ---------------- 材質 ----------------
LTEX = 'D:/chengtian/tooling/textures/LeafSet017/LeafSet017_2K-JPG_'
LCELL = [(.04, .44, .67, .99), (.58, .92, .67, .99), (.04, .44, .32, .64), (.58, .92, .32, .64), (.04, .44, .01, .31), (.58, .92, .01, .31)]


def photo_leaf_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    def img(k, col):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(LTEX + k + '.jpg', check_existing=True)
        if not col: t.image.colorspace_settings.name = 'Non-Color'
        return t
    c = img('Color', True); o = img('Opacity', False); r = img('Roughness', False); nm = img('NormalGL', False)
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
    L.new(c.outputs['Color'], mu.inputs['A']); L.new(vc.outputs['Color'], mu.inputs['B'])
    L.new(mu.outputs['Result'], B.inputs['Base Color']); L.new(o.outputs['Color'], B.inputs['Alpha'])
    ra = N.new('ShaderNodeMath'); ra.operation = 'MULTIPLY_ADD'; ra.inputs[1].default_value = .5; ra.inputs[2].default_value = .45; L.new(r.outputs['Color'], ra.inputs[0]); L.new(ra.outputs[0], B.inputs['Roughness'])
    if 'Specular IOR Level' in B.inputs: B.inputs['Specular IOR Level'].default_value = .25
    nmap = N.new('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = .8; L.new(nm.outputs['Color'], nmap.inputs['Color']); L.new(nmap.outputs['Normal'], B.inputs['Normal'])
    if 'Transmission Weight' in B.inputs: B.inputs['Transmission Weight'].default_value = .08
    return m


LFP = photo_leaf_mat('QB02_IvyLeafPhoto')
MST = K.bark_mat('QB02_VineBark', value=.55)
MPT = K.leaf_mat('QB02d_Petal', (.42, .26, .45), (.70, .52, .74), (.55, .4, .6), 0, .4, .6)
MCN = K.leaf_mat('QB02d_Center', (.6, .5, .15), (.85, .75, .3), (.7, .6, .2), 0, .2, .6)


# ---------------- 長藤：在牆面 (x, z) 上隨機走，碰到窗就往旁邊繞，會分枝 ----------------
def grow(R, starts, W, H, holes=(), up=1.0, hang=False, maxn=60, step=.06, bp=.07):
    """回傳 [(點列, 起始半徑, 末端半徑, 世代)]；點在牆上 y 由後面加"""
    def blocked(x, z):
        if x < -W / 2 + .05 or x > W / 2 - .05 or z > H or z < (-H if hang else 0): return True
        return any(a - .06 < x < b + .06 and c - .06 < z < d + .06 for a, b, c, d in holes)
    out = []; todo = [(Vector((sx, 0, sz)), Vector(d), r, 0) for sx, sz, d, r in starts]
    while todo and len(out) < maxn:
        p, d, r, gen = todo.pop(0); pts = [p.copy()]; ln = 0; hb = H * R.uniform(.85, 1.0)
        L_max = (H * (1.3 if gen == 0 else .7 / (gen * .6 + .4))) * R.uniform(.6, 1.1)
        while ln < L_max:
            g = Vector((0, 0, -1 if hang else up)) * (.25 if gen else .35)
            d = (d + Vector((R.gauss(0, .45), 0, R.gauss(0, .2))) + g * (.6 if gen else 1)).normalized()
            q = p + d * step
            if q.x < -W / 2 + .05 or q.x > W / 2 - .05 or q.z > hb or q.z < (-H if hang else 0): break   # 碰到外框就停，不沿邊爬
            tries = 0
            while blocked(q.x, q.z) and tries < 8:
                d = Vector((d.z if R.random() < .5 else -d.z, 0, d.x if R.random() < .5 else -d.x)).normalized() if tries > 3 else Vector((math.copysign(1, R.gauss(0, 1)), 0, .3)).normalized()
                q = p + d * step; tries += 1
            if blocked(q.x, q.z): break
            p = q; pts.append(p.copy()); ln += step
            if len(pts) > 3 and R.random() < (bp if gen < 2 else bp * .45) and gen < 3:
                side = Vector((-d.z, 0, d.x)) * (1 if R.random() < .5 else -1)
                todo.append((p.copy(), (d * .4 + side).normalized(), r * .55, gen + 1))
        if len(pts) > 3: out.append((pts, r, max(.0025, r * .25), gen))
    return out


def leaves_on(R, b, branches, dens=1.0, smin=.05, smax=.11, hang=False, box=None):
    n = 0
    for pts, r0, r1, gen in branches:
        for i in range(2, len(pts)):
            t = i / len(pts)
            ef = 1.
            if box:                                                                  # 靠外框漸稀，輪廓才不會方方正正
                W_, H_ = box; q = pts[i]
                ef = max(.4, min(1., (W_ / 2 - abs(q.x)) / .6, (H_ - q.z) / .6))
            if R.random() > dens * ef * (.55 + .45 * t) * (.9 if gen == 0 else 1.1): continue
            c = pts[i] + Vector((R.gauss(0, .025), 0, R.gauss(0, .025)))
            nn = (OUT + Vector((R.gauss(0, .25), 0, R.gauss(0, .2)))).normalized()
            s = R.uniform(smin, smax) * (1.15 - .4 * t)                               # 新葉小、在藤尖
            c = c + OUT * R.uniform(.015, .06 + .1 * (1 - t))                          # 葉柄把葉子撐離牆，老藤附近厚
            tng = Vector((-nn.y, nn.x, 0)); a = R.gauss(0, .75)
            al = (Vector((0, 0, -math.cos(a))) + tng * math.sin(a) + nn * R.uniform(.15, .7)).normalized()
            sd = al.cross(nn + Vector((0, 0, .35))).normalized(); u_ = sd.cross(al)
            if u_.dot(nn) < 0: u_ = -u_
            g = R.uniform(.82, 1.12); young = t > .8 and R.random() < .5
            t0 = (.85 * g, 1.0 * g, .45 * g) if young else ((1.0 * g, .82 * g, .42 * g) if R.random() < .05 else (.55 * g, .68 * g, .42 * g))
            cell = R.choice(LCELL); s2 = s * 1.45; n0 = len(b.UV)
            b.leaf(c, al, sd, u_, s2, s2 * .5, lambda u: 1., .16, -.06, .14, t0, tuple(q * 1.05 for q in t0), 5, 4, R.uniform(-.25, .25))
            u0, u1, v0, v1 = cell
            b.UV[n0:] = [(u0 + (u1 - u0) * vv, v0 + (v1 - v0) * uu) for uu, vv in b.UV[n0:]]
            n += 1
    return n


def stems(name, branches, root, R):
    k = 0
    for pts, r0, r1, gen in branches:
        P = [p + Vector((0, -(r0 * .9 + .004), 0)) for p in pts[::2]] + [pts[-1] + Vector((0, -(r1 + .003), 0))]
        if len(P) < 3: continue
        o = K.bark_tube(f'{name}_Stem{k}', P, r0, r1, MST, seed=R.uniform(0, 9), tile=.25, amp=min(.006, r0 * .35), NU=12 if r0 < .01 else 18, step=.02, moss=.3)
        o.parent = root; k += 1
        if gen == 0:                                                                 # 老藤上每隔一段的氣根（抓牆的小根）
            for i in range(4, len(pts) - 2, 5):
                c = pts[i]; rr = []
                for j in range(3):
                    d = Vector((R.uniform(-1, 1), 0, R.uniform(-1, 1))).normalized()
                    rr.append([c + Vector((0, -.004, 0)), c + d * .03 + Vector((0, -.002, 0)), c + d * .06 + Vector((R.gauss(0, .01), -.001, R.gauss(0, .01)))])
                for j, q in enumerate(rr):
                    ro = K.bark_tube(f'{name}_Rootlet{k}_{i}_{j}', q, .0025, .0008, MST, seed=j, tile=.2, amp=.0005, NU=6, step=.01, moss=0); ro.parent = root
    return k


def finish(name, root, b, ox):
    lo = b.build(name + '_Leaves', LFP); lo.parent = root
    root.location = (ox, 0, 0)


# ---------------- QB02a 整面牆 ----------------
def wall_vine(name, ox, seed):
    R = random.Random(seed); root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    br = grow(R, [(-.9, 0, (0.1, 0, 1), .02), (-.55, 0, (.3, 0, 1), .015), (1.0, 0, (-.2, 0, 1), .014), (-.1, 0, (.1, 0, 1), .011)], 3.0, 3.0, holes=[(.2, 1.2, 1.0, 2.0)], maxn=150, bp=.15)
    stems(name, br, root, R); b = K.LeafBuf(); n = leaves_on(R, b, br, 1.0, box=(3.0, 3.0)); finish(name, root, b, ox)
    print('VINE', name, len(br), 'branches', n, 'leaves', flush=True); return root


# ---------------- QB02c 簷下橫長往下垂 ----------------
def eave_vine(name, ox, seed):
    R = random.Random(seed); root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    br = []
    main = []; x = -1.3; z = -.05
    while x < 1.3:                                                                   # 沿簷下橫走的主藤
        main.append(Vector((x, 0, z))); x += .06; z = -.05 + .04 * math.sin(x * 3.1) + R.gauss(0, .006)
    br.append((main, .012, .005, 0))
    for i in range(3, len(main) - 2, 2):
        if R.random() < .55:                                                         # 往下垂的細藤：越外越長
            L_ = R.uniform(.25, 1.0); p = main[i].copy(); pts = [p.copy()]; dx = R.gauss(0, .05)
            for k in range(int(L_ / .05)):
                p = p + Vector((dx * .2 + R.gauss(0, .01), 0, -.05)); pts.append(p.copy())
            br.append((pts, .004, .0018, 1))
    stems(name, br, root, R); b = K.LeafBuf(); n = leaves_on(R, b, br, 1.25, .045, .095, True); finish(name, root, b, ox)
    print('VINE', name, len(br), 'branches', n, 'leaves', flush=True); return root


# ---------------- QB02d 開花藤 ----------------
def flower_vine(name, ox, seed):
    R = random.Random(seed); root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    br = grow(R, [(-.5, 0, (.2, 0, 1), .016), (.6, 0, (-.2, 0, 1), .013), (.05, 0, (0, 0, 1), .011)], 2.5, 2.0, maxn=90, bp=.2)
    stems(name, br, root, R); b = K.LeafBuf(); n = leaves_on(R, b, br, .9, .045, .09, box=(2.5, 2.0))
    lb = b.build(name + '_Leaves', LFP); lb.parent = root
    pb = K.LeafBuf(); cb = K.LeafBuf(); nf = 0
    for pts, r0, r1, gen in br:                                                      # 花團：開在枝的中段到末端，一團 6–14 朵
        for i in range(len(pts) // 3, len(pts), 8):
            if R.random() > .4: continue
            cen = pts[i] + OUT * R.uniform(.05, .14) + Vector((R.gauss(0, .04), 0, -R.uniform(0, .06)))
            for f in range(R.randint(6, 12)):
                c = cen + Vector((R.gauss(0, .045), R.gauss(0, .02), R.gauss(0, .045)))
                d = (OUT + Vector((R.gauss(0, .5), 0, R.gauss(0, .5)))).normalized(); x = d.orthogonal().normalized(); y = d.cross(x)
                g = R.uniform(.82, 1.15); s = R.uniform(.02, .032)
                for k in range(5):
                    a = 1.2566 * k + R.uniform(-.15, .15); o2 = x * math.cos(a) + y * math.sin(a)
                    al = (o2 + d * R.uniform(.15, .45)).normalized(); sd = d.cross(o2).normalized()
                    pb.leaf(c, al, sd, sd.cross(al) * -1, s, s * .75, K.OVAL, .25, .15, .05, (.78 * g, .78 * g, .78 * g), (1.0 * g, 1.0 * g, 1.0 * g), 3, 2)
                cb.leaf(c + d * .002, d, x, y, s * .3, s * .3, K.OVAL, 0, 0, 0, (1, 1, 1), (1, 1, 1), 2, 1)
                nf += 1
    po = pb.build(name + '_Petals', MPT); po.parent = root
    co = cb.build(name + '_Centers', MCN); co.parent = root
    root.location = (ox, 0, 0)
    print('VINE', name, len(br), 'branches', n, 'leaves', nf, 'flowers', flush=True); return root


wall_vine('QB02a_WallVine_A', -3.3, 2021)
eave_vine('QB02c_EaveVine_A', .2, 2031)
flower_vine('QB02d_FlowerVine_A', 3.4, 2041)

# ---------------- 預覽：灰泥牆、窗、簷 ----------------
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
PL = K.plaster_mat('PREVIEW_Plaster')
def box(nm, c, s, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s; o.name = nm; o.data.materials.append(mat); return o
box('PREVIEW_Wall', (0, .1, 1.6), (10, .2, 3.6), PL)
PW = bpy.data.materials.new('PREVIEW_Win'); N, L, B = K.nodes(PW); B.inputs['Base Color'].default_value = (.03, .025, .02, 1)
box('PREVIEW_Window', (-3.3 + .7, -.01, 1.5), (1.0, .03, 1.0), PW)
PG = bpy.data.materials.new('PREVIEW_Ground'); N, L, B = K.nodes(PG); B.inputs['Base Color'].default_value = (.2, .17, .12, 1)
box('PREVIEW_Ground', (0, -2, -.05), (12, 6, .1), PG)
box('PREVIEW_Eave', (.2, -.25, 3.3), (3.2, .7, .12), PW)
bpy.data.objects['QB02c_EaveVine_A'].location.z = 3.22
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
    bpy.data.objects['QB02c_EaveVine_A'].location.z = 0
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN19_Vines_{TAG}.blend', compress=True)
if 'norender' not in AV:
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    shots = {'A': ((0, -11, 1.8), (0, 0, 1.7), 30),
             'B': ((-2.6, -2.6, 1.3), (-3.6, 0, 1.0), 32),
             'C': ((3.9, -2.2, 1.4), (3.3, 0, 1.4), 34)}
    for k, (loc, tg, ln) in shots.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn19_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN19 DONE')
