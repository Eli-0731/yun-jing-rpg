# 放進場景看一次：H11 民居（village-houses-b，GLB）＋屋後的豬圈 QY01a（GLB 的 LOD0），從玩家高度和遠處各拍。
#   blender -b -P art/source/qingxi-yards-b/scene_check.py -- out=<資料夾> [gap=0.6]
# 只是看在村子裡會不會太乾淨、太亮、比例對不對；位置是示意（真正擺放由核心組做），不寫回任何匯出檔。
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qy_common as Q
from mathutils import Vector
out = Q.arg('out'); os.makedirs(out, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
EX = os.path.join(Q.REPO, 'art', 'exports')


def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


house = imp(os.path.join(EX, 'village-houses-b', 'H11_Lane4', 'H11_Lane4_v002.glb'))
for o in house:                                                                   # 只留最細的一級、不要碰撞
    if any(k in o.name for k in ('LOD1', 'LOD2', 'Collision', 'UCX_')) and o.type == 'MESH': o.hide_render = True
hlo, hhi = Q.bounds([o for o in house if o.type == 'MESH' and not o.hide_render])
pen = imp(os.path.join(EX, 'qingxi-yards-b', 'QY01a_PigPen', 'QY01a_PigPen_v001.glb'))
for o in pen:
    if o.type == 'MESH' and not o.name.endswith('LOD0'): o.hide_render = True
roots = [o for o in pen if o.parent is None]
gap = float(Q.arg('gap', .6))
for r in roots:                                                                   # 豬圈的後牆（+Y）貼著房子背面（+Y 那面），門朝外
    r.rotation_mode = 'XYZ'                                                       # GLB 匯入是四元數，不切過來改尤拉角沒有作用
    r.rotation_euler = (0, 0, math.pi)
    r.location = Vector((hlo.x + 2.2, hhi.y + 1.2 + gap, 0))
Q.stage(wall=False, samples=int(Q.arg('samples', 96)))
px, py = hlo.x + 2.2, hhi.y + 1.2 + gap
print('HOUSE', [round(v, 2) for v in hlo], [round(v, 2) for v in hhi], 'PEN at', round(px, 2), round(py, 2))
shots = [('player', (px + 3.2, py + 4.6, 1.65), (px, py, .7), 30),
         ('player_left', (px - 4.2, py + 3.8, 1.65), (px, py - .4, .9), 30),
         ('far', (px + 14, py + 16, 5.5), ((hlo.x + hhi.x) / 2, (hlo.y + hhi.y) / 2 + 1.5, 1.5), 35)]
for nm, loc, tg, ln in shots:
    Q.shoot(os.path.join(out, f'QY01a_scene_{nm}.png'), loc, tg, ln)
print('SCENE DONE')
