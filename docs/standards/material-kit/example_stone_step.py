# 完整範例：一塊打鑿石階，從建模 → 材質 → 展 UV → 烘貼圖 → 換成烘好的貼圖 → 匯出 glb（照抄就能用）
#   blender -b --factory-startup -P example_stone_step.py -- <輸出資料夾>
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ct_mats import *

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'example_out')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.world = bpy.data.worlds.new('W')

# 1. 形狀：先有崩角和不平的鑿面（res 越小面越多）
o = cut_stone('EX_Step_LOD0', (1.2, .45, .20), stone('EX_Stone', GRANITE, moss=.6), seed=3, res=.014)
for v in o.data.vertices:
    v.co.z += .10                                   # 原點在底部中心

# 2. UV（不重疊）→ 3. 烘貼圖
bpy.context.view_layer.objects.active = o
o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.01)
bpy.ops.object.mode_set(mode='OBJECT')
bake_set(o, os.path.join(OUT, 'EX_Step'), 1024)

# 4. 換成烘好的貼圖（Unity 看到的就是這個）
m = bpy.data.materials.new('EX_Step_Baked')
N, L, B = nodes(m)
for suf, inp, cs in (('Albedo', 'Base Color', 'sRGB'), ('Roughness', 'Roughness', 'Non-Color'), ('Normal', 'Normal', 'Non-Color')):
    t = N.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(OUT, f'EX_Step_{suf}.png'))
    t.image.colorspace_settings.name = cs
    if suf == 'Normal':
        nm = N.new('ShaderNodeNormalMap')
        L.new(t.outputs[0], nm.inputs['Color'])
        L.new(nm.outputs[0], B.inputs['Normal'])
    else:
        L.new(t.outputs[0], B.inputs[inp])
o.data.materials[0] = m

# 5. LOD：減面，不重烘
for k, r in ((1, .5), (2, .15)):
    d = o.copy()
    d.data = o.data.copy()
    d.name = f'EX_Step_LOD{k}'
    bpy.context.scene.collection.objects.link(d)
    x = d.modifiers.new('dec', 'DECIMATE')
    x.ratio = r
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'EX_Step.glb'), export_apply=True)
print('EXAMPLE DONE', len(o.data.polygons))
