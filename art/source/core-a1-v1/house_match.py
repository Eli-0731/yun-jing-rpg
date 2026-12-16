# 房子對照（12/01）：把某個位置的房子放到村子裡同一個位置、同一個方向，用設計圖同一個相機拍，裁同一塊，跟設計圖左右並排
#   blender -b --factory-startup -P house_match.py -- slot=H23 [file=xxx.blend] [tag=v1] [views=H1,A2]
#   → a1-scene/match/H23_<tag>.jpg（每一列：左＝設計圖、右＝我們的模型）
import bpy, sys, os, math, json
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
arg = {a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a}
SLOT = arg['slot']; TAG = arg.get('tag', 'v1')
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
VIEWD = 'D:/chengtian/1-進行中/codex-a1-views/out_village/'
OUT = A1 + 'match/'; os.makedirs(OUT, exist_ok=True)
os.environ['A1_REAL'] = '1'
src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
a = src.index('# ---------------- 平面配置'); b = src.index('def mat(')
g = {'math': math, 'os': os}
exec(src[a:b], g)
HOUSES, VIEWS, gh = g['HOUSES'], g['VIEWS'], g['gh']
hi = int(SLOT[1:]) - 1
x, y, w, d, st, face, tag = HOUSES[hi]
face = face
MINE = {
        }
path = arg.get('file') or (A1 + MINE[tag] if tag in MINE else A1 + f'gen/{SLOT}.blend')
refs = json.load(open(A1 + 'house_refs/house_refs.json', encoding='utf-8'))[SLOT]['views']
refs = sorted(refs, key=lambda r: -r['size'])
if 'views' in arg:
    refs = [r for r in refs if r['view'] in arg['views'].split(',')]
refs = refs[:4]

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
# 地面：房子周圍 80 m 照村子地形起伏
import bmesh
bm = bmesh.new(); N = 80; S = 1.2
vs = [[bm.verts.new((x + (i - N / 2) * S, y + (j - N / 2) * S, gh(x + (i - N / 2) * S, y + (j - N / 2) * S) - .02)) for j in range(N + 1)] for i in range(N + 1)]
for i in range(N):
    for j in range(N):
        bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
me = bpy.data.meshes.new('G'); bm.to_mesh(me); gob = bpy.data.objects.new('Ground', me); sc.collection.objects.link(gob)
gm = bpy.data.materials.new('G'); gm.use_nodes = True
next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.16, .13, .08, 1)
me.materials.append(gm)
# 房子
with bpy.data.libraries.load(path, link=False) as (s_, d_):
    d_.objects = [n for n in s_.objects if not n.startswith(('Plane', 'Cube', 'Camera', 'Light', 'Sun', 'Point', 'Ground', 'Floor'))]
root = bpy.data.objects.new('ROOT', None); sc.collection.objects.link(root)
for o in d_.objects:
    if o is None or o.type not in ('MESH', 'CURVE', 'EMPTY'):      # 12/06 窗門掛在 empty 底下，要一起載
        continue
    sc.collection.objects.link(o)
    if o.parent is None:
        o.parent = root
_pj = path[:-6] + '_props.json'; _C = {}      # 12/06 協作者成品（掛串、籃、篩）也要載
if os.path.exists(_pj):
    from mathutils import Matrix
    for rel, loc, rz, sc_, tilt in json.load(open(_pj)):
        if rel not in _C:
            b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A1 + 'team-assets/' + rel); bpy.context.view_layer.update(); _C[rel] = []
            for o in [o for o in bpy.data.objects if o not in b4]:
                if o.type == 'MESH' and not any(k in o.name for k in ('LOD1', 'LOD2', 'UCX', 'Collision')): _C[rel].append((o.data, o.matrix_world.copy()))
                bpy.data.objects.remove(o)
        M = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Scale(sc_, 4)
        for me, mw in _C[rel]:
            o = bpy.data.objects.new('prop', me); sc.collection.objects.link(o); o.matrix_world = M @ mw; o.parent = root
root.location = (x, y, gh(x, y) - .05); root.rotation_euler.z = math.atan2(face[1] - y, face[0] - x) + math.pi / 2
# 光：跟村子一樣的低角度暖陽＋天光
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 4.5; sun.data.color = (1, .78, .55); sun.data.angle = .03
sun.rotation_euler = (math.radians(62), 0, math.radians(150))
wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True
bg = next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .62, .72, 1); bg.inputs['Strength'].default_value = .9
sc.render.engine = 'CYCLES'
try:
    sc.cycles.device = 'GPU'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for dv in p.devices:
        dv.use = True
except Exception:
    pass
sc.cycles.samples = int(arg.get('spp', 64)); sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
sc.render.use_border = True; sc.render.use_crop_to_border = False
cams = {v[0]: v for v in VIEWS}
rows = []
for r in refs:
    v = cams[r['view']]
    bpy.ops.object.camera_add(location=v[2]); c = bpy.context.object; c.data.lens = v[4]; c.data.clip_end = 2000
    c.rotation_euler = (Vector(v[3]) - Vector(v[2])).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    x0, y0, x1, y1 = r['box']
    sc.render.border_min_x, sc.render.border_max_x = x0 / 1536, x1 / 1536
    sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / 1024, 1 - y0 / 1024
    fn = OUT + f'_{SLOT}_{r["view"]}_{TAG}.png'
    sc.render.filepath = fn
    bpy.ops.render.render(write_still=True)
    rows.append((r, fn))
json.dump([(r, fn) for r, fn in rows], open(OUT + f'_{SLOT}_{TAG}.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('MATCH DONE', SLOT, TAG)
