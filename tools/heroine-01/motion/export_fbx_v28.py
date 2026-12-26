# 模型（633 根骨頭、無動作）和動作（只有身體骨架）分開兩個檔
import bpy,sys,re
src=sys.argv[sys.argv.index('--')+1]; only=sys.argv[sys.argv.index('--')+2] if len(sys.argv)>sys.argv.index('--')+2 else 'both'; D='D:/chengtian/1-進行中/player-trial/tripo_export_v1/unity_v28/'
bpy.ops.wm.open_mainfile(filepath=src); arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
MS=[o for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers)]
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.objects.active=arm; bpy.context.scene.render.fps=60
KW=dict(use_selection=True,add_leaf_bones=False,path_mode='STRIP',apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',armature_nodetype='NULL')
def sel(L):
    for o in bpy.data.objects: o.select_set(False)
    for o in L: o.hide_set(False); o.hide_viewport=False; o.select_set(True)
if only!='anim':
    sel([arm]+MS); bpy.ops.export_scene.fbx(filepath=D+'Heroine01.fbx',object_types={'ARMATURE','MESH'},bake_anim=False,**KW)
e=bpy.data.objects.new('AnimKeep',None); bpy.context.scene.collection.objects.link(e)
for o in MS: bpy.data.objects.remove(o)
bpy.ops.object.mode_set(mode='EDIT')
for b in [b for b in arm.data.edit_bones if re.match(r'(sk_|rb[LR]_|h[msf]_|slv|ts[LR])',b.name)]: arm.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
for a in [a for a in bpy.data.actions if a.name.startswith(('Combo','Sword_'))]: bpy.data.actions.remove(a)
sel([arm,e]); bpy.ops.export_scene.fbx(filepath=D+'Heroine01_Anim.fbx',object_types={'ARMATURE','EMPTY'},bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0.0,**KW)
print('EXPORTED',len(arm.data.bones),[a.name for a in bpy.data.actions])
