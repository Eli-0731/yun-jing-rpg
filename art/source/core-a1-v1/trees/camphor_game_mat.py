# GT02 遊戲版樹皮材質修正（11/30 v003）
#   問題：整棵樹只烘一張 4096 貼圖，攤到 35 m 的樹上很糊、偏暗（跟定版 cp50 差很多）。
#   做法：LOD0 改成「重複的柳樹皮掃描圖（TileUV）× 烘焙的大塊顏色（苔、明暗，BakeUV）」，
#         法線用重複的柳樹皮法線（TileUV）；LOD1／LOD2 距離遠，維持烘焙圖。
#   blender -b --factory-startup -P camphor_game_mat.py -- [VER]
import bpy, sys, os, shutil
import numpy as np

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
VER = ARGS[0] if ARGS else 'v003'
SRC = 'D:/chengtian/4-素材與快取/bark-sample/'
OUT = SRC + 'GT02_out/'
NAME = 'GT02_ElderCamphor'
PH = SRC + '../polyhaven-bark/'
bpy.ops.wm.open_mainfile(filepath=OUT + f'{NAME}_{VER}.blend')

# 重複樹皮圖複製到 Textures（Unity 要用）
for k in ('diff', 'nor_gl'):
    shutil.copy(PH + f'bark_willow_02_{k}_2k.png', OUT + f'Textures/{NAME}_{VER}_BarkTile_{k}.png')

dimg = bpy.data.images.load(OUT + f'Textures/{NAME}_{VER}_BarkTile_diff.png', check_existing=True)
nimg = bpy.data.images.load(OUT + f'Textures/{NAME}_{VER}_BarkTile_nor_gl.png', check_existing=True)
nimg.colorspace_settings.name = 'Non-Color'
px = np.array(dimg.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]
mean = px.mean(axis=0)            # 線性空間平均色；細節圖除以它 → 平均為 1，只加細節不改整體顏色
print('TILE MEAN', mean)

old = next(m for m in bpy.data.materials if m.name.startswith('GT02_Bark'))
bake_img = {n.image.name.split('_')[-1].split('.')[0]: n.image for n in old.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'BarkTile' not in n.image.name and 'willow' not in n.image.name}
print('BAKED', list(bake_img))

hm = bpy.data.materials.new('GT02_BarkHero')
hm.use_nodes = True
N, L = hm.node_tree.nodes, hm.node_tree.links
b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
b.inputs['Roughness'].default_value = .88
ub = N.new('ShaderNodeUVMap'); ub.uv_map = 'BakeUV'
ut = N.new('ShaderNodeUVMap'); ut.uv_map = 'TileUV'
tb = N.new('ShaderNodeTexImage'); tb.image = bake_img['BaseColor']; L.new(ub.outputs[0], tb.inputs[0])
ta = N.new('ShaderNodeTexImage'); ta.image = bake_img['AO']; L.new(ub.outputs[0], ta.inputs[0])
td = N.new('ShaderNodeTexImage'); td.image = dimg; L.new(ut.outputs[0], td.inputs[0])
tn = N.new('ShaderNodeTexImage'); tn.image = nimg; L.new(ut.outputs[0], tn.inputs[0])
k = N.new('ShaderNodeMixRGB'); k.blend_type = 'MULTIPLY'; k.inputs[0].default_value = 1.0
k.inputs[2].default_value = (1 / mean[0], 1 / mean[1], 1 / mean[2], 1)
L.new(td.outputs[0], k.inputs[1])
m1 = N.new('ShaderNodeMixRGB'); m1.blend_type = 'MULTIPLY'; m1.inputs[0].default_value = 1.0
L.new(tb.outputs[0], m1.inputs[1]); L.new(k.outputs[0], m1.inputs[2])
m2 = N.new('ShaderNodeMixRGB'); m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = .45
L.new(m1.outputs[0], m2.inputs[1]); L.new(ta.outputs[0], m2.inputs[2])
L.new(m2.outputs[0], b.inputs['Base Color'])
nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'TileUV'; nm.inputs['Strength'].default_value = 1.0
L.new(tn.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])

w0 = bpy.data.objects[f'{NAME}_Wood_LOD0']
assert 'TileUV' in w0.data.uv_layers
w0.data.materials.clear(); w0.data.materials.append(hm)
print('HERO MAT SET')

bpy.ops.wm.save_as_mainfile(filepath=OUT + f'{NAME}_{VER}.blend')
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.select_set(True)
bpy.ops.export_scene.fbx(filepath=OUT + f'{NAME}_{VER}.fbx', use_selection=True, apply_unit_scale=True,
                         axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False)
try:
    bpy.ops.export_scene.gltf(filepath=OUT + f'{NAME}_{VER}.glb', use_selection=True, export_format='GLB')
except Exception as e:
    print('gltf', e)
print('GAMEMAT DONE')
