"""Read-only verification of the delivered v002 Blender and GLB files."""
import bpy, json, os, struct, sys

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'out')
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import qa_check

report={}
for code in ('PR01','PR02','PR03','PR04'):
 ob=bpy.data.objects[code+'_LOD0'];lod=bpy.data.objects[code+'_LOD1']
 q=qa_check.run(objects=[ob.name],profile='game')
 path=os.path.join(OUT,code+'_MarketProp_v002.glb')
 with open(path,'rb') as f:
  header=f.read(20);length=struct.unpack_from('<I',header,12)[0]
  data=json.loads(f.read(length).decode('utf-8'))
 images=data.get('images',[])
 report[code]={
  'dimensions_m':list(ob.dimensions),'origin_m':list(ob.location),
  'scale':list(ob.scale),'lod1_scale':list(lod.scale),
  'lod0_tris':sum(len(p.vertices)-2 for p in ob.data.polygons),
  'lod1_tris':sum(len(p.vertices)-2 for p in lod.data.polygons),
  'uv_layers':len(ob.data.uv_layers),
  'qa_pass':q['pass'],'qa_error_count':len(q['errors']),
  'qa_errors':q['errors'][:12],'qa_warnings':q['warnings'][:8],
  'glb_nodes':[n.get('name') for n in data.get('nodes',[])],
  'glb_images':len(images),'embedded_images':all('bufferView' in i for i in images),
  'normal_texture':any('normalTexture' in m for m in data.get('materials',[])),
  'glb_bytes':os.path.getsize(path)}
 print('VERIFY',code,report[code],flush=True)
with open(os.path.join(OUT,'verification_v002.json'),'w',encoding='utf-8') as f:
 json.dump(report,f,ensure_ascii=False,indent=2)
