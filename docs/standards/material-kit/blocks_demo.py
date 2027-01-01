# ct_blocks.py 每個函式的樣子：石拱門洞、留門洞的牆、彎成一圈的井圈、缺幾塊的石板路
#   blender -b --factory-startup -P blocks_demo.py -- <輸出.jpg>
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ct_blocks import *

OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
M = masonry_mat('Granite', damp=.5)

# 1. 石拱：拱石一圈，牆的石頭用 round_arc 沿著它切齊
S = Stones(11, .022)
SP, TH, SPR = 2.4, .42, 1.5                                    # 內寬、拱石厚、起拱高度
cx, R = 1.3 + SP / 2, SP / 2 + TH
arch(S, SP, 1.0, TH, SPR, org=(1.3, 0, 0))
for x0, x1 in ((0, cx - SP / 2 - .005), (cx + SP / 2 + .005, 5.0)):      # 兩邊的石墩，從地面到起拱高度
    wall(S, x1 - x0, SPR, D=1.0, course=(.24, .36), stone_len=(.35, .8), batter=0, cap=0, org=(x0, 0, 0))
wall(S, 5.0, 2.25, D=.5, course=(.20, .34), stone_len=(.28, .7), batter=0, org=(0, 0, SPR), round_arc=(cx, 0, R))
S.done('Gate', M)
for c, s in ((((cx - R) / 2, .4, 1.8), (cx - R - .15, .5, 3.4)), (((cx + R + 5) / 2, .4, 1.8), (5 - cx - R - .15, .5, 3.4)), ((cx, .45, SPR + R + .25), (3.6, .4, .30))):
    soil('B', c, s)                                            # 土只放在石頭後面看不到的地方

# 2. 井圈：把一面矮牆彎成一圈
S = Stones(4, .016)
RI, CI = .62, 2 * math.pi * .62


def ring(P):
    a, r = P[:, 0] / CI * 2 * math.pi, RI - P[:, 1]
    return np.stack([7.0 + np.sin(a) * r, .2 - np.cos(a) * r, P[:, 2]], 1)


wall(S, CI, .72, D=.24, course=(.18, .26), stone_len=(.3, .6), batter=.02, cap=.13, place=lambda P: ring(P * (1, 1, 1) + (0, -.12, 0)))
S.done('Well', M)
bpy.ops.mesh.primitive_cylinder_add(radius=.55, depth=.3, location=(7.0, .2, .02))
bpy.context.object.data.materials.append(soil('x', (0, 0, -9), (.1, .1, .1)).data.materials[0])

# 3. 舊石板路：缺一成半
S = Stones(8, .02)
paving(S, 9.2, 2.4, lost=.15, org=(-.4, -2.5, .02))
S.done('Road', M)
g = bpy.data.materials.new('Ground')
N, L, B = nodes(g)
L.new(ramp(N, L, nz(N, L, 5, 10, .7), [(.3, (.030, .024, .015)), (.7, (.13, .105, .07))]), B.inputs['Base Color'])
L.new(bump(N, L, nz(N, L, 14, 12, .75), .8, .03), B.inputs['Normal'])
soil('G', (0, 0, -.52), (80, 80, 1), g)

w = bpy.data.worlds.new('W')
sc.world = w
w.use_nodes = True
b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
b.inputs[0].default_value, b.inputs[1].default_value = (.60, .72, .92, 1), .85
su = bpy.data.lights.new('sun', 'SUN')
su.energy, su.angle, su.color = 6.0, .012, (1, .90, .76)
so = bpy.data.objects.new('sun', su)
so.rotation_euler = (math.radians(50), 0, math.radians(-42))
sc.collection.objects.link(so)
cd = bpy.data.cameras.new('c')
co = bpy.data.objects.new('c', cd)
sc.collection.objects.link(co)
sc.camera, cd.lens = co, 28
co.location = (4.6, -7.2, 1.75)
co.rotation_euler = (Vector((3.9, 0, 1.55)) - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'OPTIX'
pr.get_devices()
for d in pr.devices:
    d.use = d.type == 'OPTIX'
sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'GPU', 128, True
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1500, 860
sc.render.image_settings.file_format = 'JPEG'
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('DEMO DONE')
