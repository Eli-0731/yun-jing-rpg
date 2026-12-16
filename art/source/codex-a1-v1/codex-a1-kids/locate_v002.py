import bpy,sys,os
sys.dont_write_bytecode=True
sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
import qa_check
root=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=root+'/out/A1_Kids_v002.blend')
for c in bpy.data.collections:c.hide_viewport=False
bpy.context.view_layer.update()
s=open(qa_check.__file__,encoding='utf8').read()
s=s.replace('(zf_pairs if d > 0 else contact_pairs).add','print("PAIR",d,ti,tj,tuple(p-obs[0].location),[(v-obs[0].location)[:] for v in [a,b,c,a2,b2,c2]]);(zf_pairs if d > 0 else contact_pairs).add')
exec(s,qa_check.__dict__)
for o in bpy.context.scene.objects:
 print(o.name,"REPAIRS",o.data.validate(verbose=True))
 r=qa_check.run(objects=[o.name],profile='game',eps=.000003,tol=.0025)
 print(o.name,r['errors'],r['warnings'])
