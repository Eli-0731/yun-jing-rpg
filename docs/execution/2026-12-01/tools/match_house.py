# 同鏡位對照：把你做好的房子放到村子裡它的位置和朝向，用設計圖同一台相機拍，裁出跟參考圖同一塊，左右並排
#   blender -b --factory-startup -P docs/execution/2026-12-01/tools/match_house.py -- slot=H12 file=<你的.blend 或 .fbx> tag=v1
#   接著 python docs/execution/2026-12-01/tools/sheet.py H12 v1 → match/H12_v1.jpg（每一列：左＝設計圖、右＝你的模型）
#   模型規則：原點在房子底面中心、z=0 是地面，正面朝 Blender −Y（跟 VH04 一樣）。
import bpy, sys, os, math, json
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
arg = {a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(HERE, 'a1_houses_cameras.json'), encoding='utf-8'))
SLOT, TAG, PATH = arg['slot'], arg.get('tag', 'v1'), arg['file']
OUT = os.path.join(HERE, 'match'); os.makedirs(OUT, exist_ok=True)
H = DATA['houses'][SLOT]

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
before = set(bpy.data.objects)
if PATH.lower().endswith('.fbx'):
    bpy.ops.import_scene.fbx(filepath=PATH)
elif PATH.lower().endswith(('.glb', '.gltf')):
    bpy.ops.import_scene.gltf(filepath=PATH)
else:
    with bpy.data.libraries.load(PATH, link=False) as (s_, d_):
        d_.objects = [n for n in s_.objects]
    for o in d_.objects:
        if o is not None and o.type in ('MESH', 'CURVE', 'EMPTY'):
            sc.collection.objects.link(o)
new = [o for o in bpy.data.objects if o not in before]
root = bpy.data.objects.new('ROOT', None); sc.collection.objects.link(root)
for o in new:
    if any(k in o.name for k in ('LOD1', 'LOD2', 'UCX', 'Collision')) or o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True); continue
    if o.parent is None:
        o.parent = root
root.location = (H['x'], H['y'], 0); root.rotation_euler.z = math.radians(H['rot_z_deg'])
bpy.ops.mesh.primitive_plane_add(size=120, location=(H['x'], H['y'], -.01))
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .78, .55)
s.rotation_euler = (math.radians(62), 0, math.radians(150))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .62, .72, 1); bg.inputs['Strength'].default_value = .9
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
sc.render.use_border = True; sc.render.use_crop_to_border = False
rows = []
for v in H['views']:
    cam = DATA['cameras'][v['view']]
    bpy.ops.object.camera_add(location=cam['loc']); c = bpy.context.object; c.data.lens = cam['lens_mm']; c.data.clip_end = 2000
    c.rotation_euler = (Vector(cam['target']) - Vector(cam['loc'])).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    x0, y0, x1, y1 = v['box']
    sc.render.border_min_x, sc.render.border_max_x = x0 / 1536, x1 / 1536
    sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / 1024, 1 - y0 / 1024
    fn = os.path.join(OUT, f'_{SLOT}_{v["view"]}_{TAG}.png'); sc.render.filepath = fn
    bpy.ops.render.render(write_still=True)
    rows.append((v, fn))
print('RENDERED', SLOT, TAG, '→ 接著跑：python docs/execution/2026-12-01/tools/sheet.py', SLOT, TAG)
