# 工作包 docs/execution/2026-12-04/tools/render_item.py 的本機版：只把開頭的 read_factory_settings 換成刪物件，其餘一樣（同一盞太陽、同角度、1.75 m 人形尺）。
# 單件驗收渲染：同一盞白天的太陽、三個角度＋一張材質特寫，旁邊放 1.75 m 人形尺
#   blender -b --factory-startup -P docs/execution/2026-12-04/tools/render_item.py -- <你的 .blend／.glb／.fbx> <輸出資料夾> <ID>
# .blend 會把裡面的網格全部放進來（名字有 LOD1、LOD2、Collision 的會跳過）
import bpy, sys, os, math
from mathutils import Vector

src, out, ID = sys.argv[sys.argv.index('--') + 1:][:3]
os.makedirs(out, exist_ok=True)
for _o in list(bpy.data.objects): bpy.data.objects.remove(_o, do_unlink=True)   # 本機：不用 read_factory_settings（會關掉擴充套件）
sc = bpy.context.scene
if src.lower().endswith('.blend'):
    with bpy.data.libraries.load(src) as (a, b):
        b.objects = a.objects
    for o in b.objects:
        if o:
            sc.collection.objects.link(o)
elif src.lower().endswith('.fbx'):
    bpy.ops.import_scene.fbx(filepath=src)
else:
    bpy.ops.import_scene.gltf(filepath=src)
for o in list(sc.objects):
    if o.type in ('LIGHT', 'CAMERA') or (o.type == 'MESH' and any(k in o.name.lower() for k in ('lod1', 'lod2', 'collision', 'collider', 'ucx_'))):
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
P = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == 'MESH' for c in o.evaluated_get(dg).bound_box]
mn = Vector([min(p[i] for p in P) for i in range(3)])
mx = Vector([max(p[i] for p in P) for i in range(3)])
c = (mn + mx) / 2
S = max((mx - mn).length, .3)
print('SIZE m', [round(v, 3) for v in (mx - mn)], 'MIN Z', round(mn.z, 3), 'TRIS', sum(len(o.data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == 'MESH'))


def simple(n, col):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = .95
    return m


bpy.ops.mesh.primitive_plane_add(size=400)
bpy.context.object.data.materials.append(simple('G', (.22, .19, .14)))
hm = simple('Human', (.25, .35, .6))          # 1.75 m 人形尺
hx = mn.x - .45
for r, z, d in ((.19, .78, 1.1), (.11, 1.62, .26)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=(hx, c.y, z))
    bpy.context.object.data.materials.append(hm)
sc.render.engine = 'CYCLES'
sc.cycles.samples = 128
sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'METAL'):
        try:
            pr.compute_device_type = t
            break
        except TypeError:
            pass
    pr.get_devices()
    for d in pr.devices:
        d.use = True
    sc.cycles.device = 'GPU'
except Exception as e:
    print('用 CPU', e)
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('W')
sc.world = w
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .74, .9, 1)
bg.inputs[1].default_value = .75
s = bpy.data.lights.new('Sun', 'SUN')
s.energy = 5
s.angle = .02
s.color = (1, .95, .86)
so = bpy.data.objects.new('Sun', s)
so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38))
sc.collection.objects.link(so)
cd = bpy.data.cameras.new('C')
co = bpy.data.objects.new('C', cd)
sc.collection.objects.link(co)
sc.camera = co
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
for n, az, el, k, lens in (('front', 0, 12, 1.75, 45), ('left', -42, 20, 1.75, 45), ('back', 150, 20, 1.75, 45), ('closeup', -18, 14, .62, 50)):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    t = c.copy()
    co.location = t + d * S * k
    co.location.z = max(co.location.z, .12)
    cd.lens = lens
    cd.clip_start = .01
    co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, f'{ID}_{n}.png')
    bpy.ops.render.render(write_still=True)
print('RENDER ITEM DONE')
