import bpy, sys, os, json, struct
ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'out')
sys.path.insert(0,r'C:\Users\User\.agents\skills\blender-asset-qa\scripts')
import qa_check

result={}
for key in ('PR12','PR13'):
    name=key+'_v002_LOD0_BAKED'
    ob=bpy.data.objects[name]
    qa=qa_check.run(objects=[name],profile='game')
    path=os.path.join(OUT,key+'_SceneProp_v002.glb')
    raw=open(path,'rb').read();magic,version,total=struct.unpack_from('<III',raw)
    jlen,jtyp=struct.unpack_from('<II',raw,12)
    data=json.loads(raw[20:20+jlen].decode('utf8').rstrip(' \x00'))
    nodes=data['nodes']
    i0=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD0_BAKED'))
    i1=next(i for i,n in enumerate(nodes) if n.get('name','').endswith('LOD1_BAKED'))
    result[key]={
        'qa_pass':qa['pass'],'qa_errors':qa['errors'],'qa_warnings':qa['warnings'],
        'qa_mesh':qa['objects'][name],
        'mesh_validate':ob.data.validate(verbose=False,clean_customdata=False),
        'glb_bytes':len(raw),'glb_valid_header':magic==0x46546C67 and version==2 and total==len(raw),
        'glb_meshes':len(data.get('meshes',[])),'glb_images':len(data.get('images',[])),
        'lod_extension':nodes[i0].get('extensions',{}).get('MSFT_lod',{}).get('ids')==[i1],
        'lod1_hidden_from_default_scene':all(i1 not in s['nodes'] for s in data['scenes'])}
    print('QA',key,'pass',qa['pass'],'errors',len(qa['errors']),'warnings',len(qa['warnings']),flush=True)
with open(os.path.join(OUT,'qa_results_v002.json'),'w',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)

roundtrip={}
for key in ('PR12','PR13'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(OUT,key+'_SceneProp_v002.glb'))
    meshes=[o for o in bpy.data.objects if o.type=='MESH']
    roundtrip[key]={
        'mesh_count':len(meshes),'image_count':len(bpy.data.images),
        'material_count':len(bpy.data.materials),
        'tris':sum(sum(len(p.vertices)-2 for p in ob.data.polygons) for ob in meshes),
        'mesh_names':[ob.name for ob in meshes]}
    print('ROUNDTRIP',key,roundtrip[key],flush=True)
with open(os.path.join(OUT,'roundtrip_v002.json'),'w',encoding='utf8') as f:json.dump(roundtrip,f,ensure_ascii=False,indent=2)
