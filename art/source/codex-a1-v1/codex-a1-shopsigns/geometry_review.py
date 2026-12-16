import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import review_shots
p=Path.cwd()
bpy.ops.wm.open_mainfile(filepath=str(p/'out/A1_ShopSigns_v001.blend'))
for mode in ('random','wire'):
    obs=[o for o in bpy.context.scene.objects if o.name.endswith('0' if mode=='wire' else '1')]
    for o in obs:o.hide_set(False)
    review_shots.run(objects=[o.name for o in obs],out=str(p/'work'/(mode+'.png')),views=['front','three_quarter'],mode=mode,res=620)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(p/'out/LF06a_Wine.glb'))
print('IMPORT VISIBILITY',[(o.name,o.visible_get(),o.hide_render,len(o.users_collection)) for o in bpy.context.scene.objects])

