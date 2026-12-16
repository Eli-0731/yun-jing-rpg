import bpy, sys, os, json, struct
from mathutils import Vector
ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'out')
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import qa_check
result={}
for key in ('PR11','PR12','PR13','PR14'):
    ob=bpy.data.objects[key+'_LOD0_BAKED']
    lo=Vector((1e6,1e6,1e6)); hi=Vector((-1e6,-1e6,-1e6))
    for v in ob.data.vertices:
        p=ob.matrix_world@v.co
        for i in range(3):lo[i]=min(lo[i],p[i]);hi[i]=max(hi[i],p[i])
    qa=qa_check.run(objects=[ob.name],profile='game')
    glb=os.path.join(OUT,key+'_SceneProp_v001.glb')
    raw=open(glb,'rb').read(); magic,version,total=struct.unpack_from('<III',raw)
    jlen,jtyp=struct.unpack_from('<II',raw,12)
    data=json.loads(raw[20:20+jlen].decode('utf8').rstrip(' \x00'))
    nodes=data['nodes']; l0=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD0_BAKED'))
    l1=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD1_BAKED'))
    info={'bounds_min':[round(x,4) for x in lo],'bounds_max':[round(x,4) for x in hi],
          'dimensions':[round(hi[i]-lo[i],4) for i in range(3)],'qa_pass':qa['pass'],
          'qa_error_count':len(qa['errors']),'qa_warning_count':len(qa['warnings']),
          'qa_errors':qa['errors'],'qa_warnings':qa['warnings'],
          'qa_mesh':qa['objects'][ob.name],
          'glb_bytes':len(raw),'glb_valid_header':magic==0x46546C67 and version==2 and total==len(raw),
          'glb_meshes':len(data['meshes']),'glb_images':len(data['images']),
          'lod_extension':nodes[l0].get('extensions',{}).get('MSFT_lod',{}).get('ids')==[l1],
          'lod1_hidden_from_default_scene':all(l1 not in s['nodes'] for s in data['scenes'])}
    result[key]=info
    print('QA',key,'tris',info['qa_mesh']['tris'],'bounds',info['dimensions'],'errors',info['qa_error_count'],'warnings',info['qa_warning_count'],'glb',info['glb_valid_header'],flush=True)
with open(os.path.join(OUT,'qa_results.json'),'w',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
