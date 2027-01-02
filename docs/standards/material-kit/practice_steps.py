# 練習件：五級石階＋左邊一段擋土牆＋前面一小片石板（三個人都先做這一件，跟 images/practice_core.jpg 並排）
#   blender -b --factory-startup -P practice_steps.py -- <輸出資料夾> <階段 1–6> [寬]
#   階段：1 方塊　2 一塊一塊疊　3 崩角、歪斜、踩凹　4 石材三種大小的紋路　5 黑泥、潮濕和苔長在該長的地方　6 烘成貼圖的遊戲版（要跟 5 看起來一樣）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ct_blocks import *

A = sys.argv[sys.argv.index('--') + 1:]
OUT, ST, RW = A[0], int(A[1]), int(A[2]) if len(A) > 2 else 1200
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
W, N_, RI, TR = 2.4, 5, .16, .34
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'OPTIX'
pr.get_devices()
for d in pr.devices:
    d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'                                  # 烘貼圖也要用顯示卡，用 CPU 會慢十倍（沒有 NVIDIA 就把 OPTIX 改成 HIP 或 METAL）


def flat(name, c):
    m = bpy.data.materials.new(name)
    B = nodes(m)[2]
    B.inputs['Base Color'].default_value, B.inputs['Roughness'].default_value = (*c, 1), .9
    return m


def box(c, s, m):
    o = soil('B', c, s, m)
    return o


if ST == 1:
    g = flat('Clay', (.15, .145, .135))
    for i in range(N_):
        box((W / 2, i * TR + (N_ - i) * TR / 2, (i + .5) * RI), (W, (N_ - i) * TR, RI), g)
    box((-.17, 1.05, .65), (.34, 2.3, 1.3), g)
    box((W / 2 - .1, -.6, -.06), (W + .5, 1.2, .12), g)
else:
    kw = dict(chip=0, rough=0, bev=.005) if ST == 2 else {}
    mat = flat('Clay', (.15, .145, .135)) if ST < 4 else masonry_mat('Granite', moss=1. if ST >= 5 else 0, dirt=1. if ST >= 5 else .0, damp=.45 if ST >= 5 else None)
    wear = .016 if ST > 2 else 0
    turn = lambda P: np.stack([-P[:, 1], P[:, 0] - .1, P[:, 2]], 1)                    # 牆轉 90 度，正面朝 +X（面向石階）

    def build(k=1.):
        """k＝格子放大幾倍：1 是細模，4 是遊戲用的粗模。seed 一樣，石頭就一樣"""
        S = Stones(7, .016 * k, **kw)
        steps(S, W, N_, RI, TR, wear)
        r = [S.done('Steps', mat)]
        S = Stones(21, .018 * k, **kw)
        wall(S, 2.3, 1.3, D=.34, course=(.15, .27), stone_len=(.24, .62), place=turn)
        r.append(S.done('Wall', mat))
        S = Stones(5, .016 * k, **kw)
        paving(S, W + .5, 1.2, org=(-.35, -1.215, 0))
        for _ in range(0 if ST < 3 else 46):                                          # 牆腳、階邊掉下來的碎石
            q = S.rg.uniform(.02, .075)
            x, y = [(S.rg.uniform(2.42, 2.75), S.rg.uniform(-.2, 1.6)), (S.rg.uniform(-.55, 2.8), -1.25 - abs(S.rg.normal(0, .12))), (S.rg.uniform(-.75, -.38), S.rg.uniform(-1.1, .1))][S.rg.integers(3)]
            S.block(q * S.rg.uniform(.7, 1.5, 3), at((x, y, -.03 + q * .25), S.rg.uniform(-25, 25, 3)), bev=.02, chip=.8)
        r.append(S.done('Paving', mat))
        return r
    hi = build()
    if ST == 6:
        lo = build(4.5)
        L3 = []
        for h, l, n in zip(hi, lo, ('Steps', 'Wall', 'Paving')):                      # 一件一張貼圖，近看才不會糊
            l.name = f'PR_{n}_LOD0'
            bake_high_to_low([h], l, os.path.join(OUT, f'PR_{n}'), 2048)
            L3 += lods(l)
        for o in hi:
            bpy.data.objects.remove(o)
        for o in L3:
            o.hide_render = 'LOD0' not in o.name
        bpy.ops.object.select_all(action='DESELECT')
        for o in L3:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'PR_Steps.glb'), use_selection=True, export_apply=True)
        print('LOD0 三角面', sum(len(p.vertices) - 2 for o in lo for p in o.data.polygons))
    for i in range(N_):                                                               # 土也要一級一級，不然會蓋住石階
        soil('S1', (W / 2, (i * TR + .10 + N_ * TR + .1) / 2, (i + .5) * RI - .03), (W - .06, N_ * TR + .1 - i * TR - .10, RI))
    soil('S2', (-.19, 1.05, .55), (.2, 2.2, 1.05))
    soil('S3', (W / 2 - .1, -.62, -.10), (W + .45, 1.14, .14))
# 後面的土坡和地面
gr = bpy.data.materials.new('Ground')
N, L, B = nodes(gr)
L.new(ramp(N, L, nz(N, L, 5, 10, .7), [(.3, (.030, .024, .015)), (.7, (.13, .105, .07))]), B.inputs['Base Color'])
L.new(bump(N, L, nz(N, L, 14, 12, .75), .8, .03), B.inputs['Normal'])
B.inputs['Roughness'].default_value = 1
soil('G0', (0, 0, -.53), (60, 60, 1.), gr)
soil('G1', (W / 2, N_ * TR + 5.1, N_ * RI / 2 - .02), (40, 10, N_ * RI), gr)
soil('G2', (-5.36, 5, .3), (10, 10.1, 1.2), gr)
# 固定鏡頭：玩家眼高、傍晚前的斜光（每一階段都一樣，才比得出來）
w = bpy.data.worlds.new('W')
sc.world = w
w.use_nodes = True
b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
b.inputs[0].default_value, b.inputs[1].default_value = (.60, .72, .92, 1), .85
su = bpy.data.lights.new('sun', 'SUN')
su.energy, su.angle, su.color = 6.2, .012, (1, .90, .76)
so = bpy.data.objects.new('sun', su)
so.rotation_euler = (math.radians(52), 0, math.radians(38))
sc.collection.objects.link(so)
cd = bpy.data.cameras.new('c')
co = bpy.data.objects.new('c', cd)
sc.collection.objects.link(co)
sc.camera = co
cd.lens = 32
sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'GPU', 128, True
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = RW, int(RW * .66)
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 93
for n, p, t, l in (('a', (2.75, -2.9, 1.6), (.75, .75, .42), 30), ('b', (1.15, -.85, .95), (.25, .55, .42), 42)):
    co.location = p
    co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = l
    sc.render.filepath = os.path.join(OUT, f'p{ST}_{n}.jpg')
    bpy.ops.render.render(write_still=True)
print('PRACTICE DONE', ST)
