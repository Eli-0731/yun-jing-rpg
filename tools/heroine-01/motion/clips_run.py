import bpy,sys,os
D='D:/chengtian/1-進行中/player-trial/tripo_export_v1/'; a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=D+'heroine01_base_v29f.blend'); exec(open(D+'mk.py',encoding='utf-8').read())
for f in a[1:]: print('MK file',f); exec(open(D+f,encoding='utf-8').read())
# 舊動作裡的布料曲線刪掉（遊戲裡即時算）
for act in bpy.data.actions:
    cb=act.layers[0].strips[0].channelbags[0]
    for fc in [c for c in cb.fcurves if re.match(r'pose.bones\["(skirt|robe|hair|slv|sleeve|sk_|rb|hm_|hs_|hf_|ts)',c.data_path)]: cb.fcurves.remove(fc)
A.animation_data.action=None
for pb in PB: pb.matrix_basis.identity()
old=json.load(open(D+'unity_v25/combo6_meta.json')); old.update(META); open(D+'unity_v28/clips_meta.json','w').write(json.dumps(META)); bpy.ops.wm.save_as_mainfile(filepath=D+a[0]); print('MK saved',a[0],[x.name for x in bpy.data.actions])
