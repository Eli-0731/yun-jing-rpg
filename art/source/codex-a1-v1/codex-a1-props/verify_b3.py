"""Run inside Blender against batch three, writing concise automated QA."""
import bpy, json, os, sys
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import qa_check
root=os.path.dirname(os.path.abspath(__file__))
summary={}
for code in ('PR07','PR08','PR09','PR10'):
 name=code+'_LOD0'
 result=qa_check.run(objects=[name],profile='game',max_tris=300000)
 summary[code]={
  'pass':result['pass'],
  'errors':result['errors'][:20],
  'errors_total':len(result['errors']),
  'warnings':result['warnings'][:20],
  'warnings_total':len(result['warnings']),
  'ground_z':result['ground_z'],
  'zfighting_count':len(result['zfighting']),
  'floating_count':len(result['floating']),
  'back_to_back_count':len(result['back_to_back']),
  'objects':result['objects'],
 }
 print('QA',code,'pass',result['pass'],'errors',len(result['errors']),'warnings',len(result['warnings']),flush=True)
with open(os.path.join(root,'out','qa_summary_b3.json'),'w',encoding='utf-8') as f:json.dump(summary,f,ensure_ascii=False,indent=2)
