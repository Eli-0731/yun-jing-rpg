"""Read-only QA for the B3 v002 Blender file."""
import bpy, json, os, sys
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import qa_check
root=os.path.dirname(os.path.abspath(__file__))
names=['PR07_VegetableSet_v002_LOD0','PR10_Sundries_LOD0','PR10_Steelyard']
names += ['PR10_HangingBasket_%02d_LOD0'%i for i in range(1,4)]
results={}
for name in names:
    result=qa_check.run(objects=[name],profile='game',max_tris=300000)
    results[name]={key:result[key] for key in ('pass','errors','warnings','ground_z','objects')}
    results[name]['zfighting_count']=len(result['zfighting'])
    results[name]['floating_count']=len(result['floating'])
    print('QA',name,'pass',result['pass'],'errors',len(result['errors']),'warnings',len(result['warnings']),flush=True)
for name in ['PR10_Steelyard']+['PR10_HangingBasket_%02d_LOD0'%i for i in range(1,4)]:
    ob=bpy.data.objects[name]
    results[name]['pivot_world']=list(ob.matrix_world.translation)
    results[name]['local_z_max']=max(v.co.z for v in ob.data.vertices)
with open(os.path.join(root,'out','qa_summary_b3_v002.json'),'w',encoding='utf-8') as handle:
    json.dump(results,handle,ensure_ascii=False,indent=2,default=str)
