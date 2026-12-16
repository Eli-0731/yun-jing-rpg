"""Read-only validation of the saved A1 market assets."""
import bpy, json, os, struct, sys
ROOT=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(ROOT,'out')
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import qa_check
report={}
for code in ('PR01','PR02','PR03','PR04'):
 ob=bpy.data.objects[code+'_LOD0']; lod=bpy.data.objects[code+'_LOD1']
 q=qa_check.run(objects=[ob.name],profile='game')
 path=os.path.join(OUT,code+'_MarketProp_v001.glb')
 with open(path,'rb') as f:
  header=f.read(20);length=struct.unpack_from('<I',header,12)[0]
  data=json.loads(f.read(length).decode('utf-8'))
 images=data.get('images',[])
 report[code]={
  'dimensions':list(ob.dimensions),'origin':list(ob.location),
  'scale':list(ob.scale),'lod1_scale':list(lod.scale),
  'qa_pass':q['pass'],'qa_errors':q['errors'][:5],
  'qa_error_count':len(q['errors']),'qa_warnings':q['warnings'][:5],
  'glb_nodes':[n.get('name') for n in data.get('nodes',[])],
  'glb_meshes':len(data.get('meshes',[])),'glb_images':len(images),
  'embedded_images':all('bufferView' in i for i in images),
  'normal_texture':any('normalTexture' in m for m in data.get('materials',[])),
  'glb_bytes':os.path.getsize(path)}
 print('VERIFY',code,report[code],flush=True)
with open(os.path.join(OUT,'verification.json'),'w',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
