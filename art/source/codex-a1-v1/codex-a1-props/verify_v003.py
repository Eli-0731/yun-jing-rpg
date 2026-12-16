"""Read-only checks for the delivered PR01 v003 Blender scene and GLB."""
import bpy, json, os, struct

root=os.path.dirname(os.path.abspath(__file__))
out=os.path.join(root,'out')
lod0=bpy.data.objects['PR01_LOD0']; lod1=bpy.data.objects['PR01_LOD1']
glb=os.path.join(out,'PR01_MarketProp_v003.glb')
with open(glb,'rb') as f:
    header=f.read(20)
    glb_length=struct.unpack_from('<I',header,8)[0]
    json_length=struct.unpack_from('<I',header,12)[0]
    data=json.loads(f.read(json_length).decode('utf-8'))
images=data.get('images',[])
required=['A1_MarketProps_v003.blend','PR01_MarketProp_v003.glb',
          'T_PR01_BaseColor_v003.png','T_PR01_Normal_v003.png',
          'T_PR01_Roughness_v003.png','check_PR01_v003.png','check_compare_v003.png']
files={n:os.path.getsize(os.path.join(out,n)) for n in required}
result={
    'files_bytes':files,
    'lod0_tris':sum(len(p.vertices)-2 for p in lod0.data.polygons),
    'lod1_tris':sum(len(p.vertices)-2 for p in lod1.data.polygons),
    'lod0_dimensions_m':list(lod0.dimensions),
    'lod0_origin_m':list(lod0.location),
    'lod0_scale':list(lod0.scale),
    'lod0_uv_layers':len(lod0.data.uv_layers),
    'has_source':bpy.data.objects.get('PR01_RopeBoundStall_v003_SOURCE') is not None,
    'other_props_present':all(bpy.data.objects.get(n+'_LOD0') is not None for n in ('PR02','PR03','PR04')),
    'glb_length_matches':glb_length==files['PR01_MarketProp_v003.glb'],
    'glb_nodes':[n.get('name') for n in data.get('nodes',[])],
    'glb_images':len(images),
    'glb_images_embedded':all('bufferView' in i for i in images),
    'glb_normal_texture':any('normalTexture' in m for m in data.get('materials',[])),
    'glb_roughness_texture':any('pbrMetallicRoughness' in m and 'metallicRoughnessTexture' in m['pbrMetallicRoughness'] for m in data.get('materials',[])),
}
for n in required:
    if n.endswith('.png'):
        with open(os.path.join(out,n),'rb') as f:
            head=f.read(24)
        result[n+'_size_px']=list(struct.unpack('>II',head[16:24]))
with open(os.path.join(out,'verification_v003.json'),'w',encoding='utf-8') as f:
    json.dump(result,f,ensure_ascii=False,indent=2)
print('VERIFY_V003',json.dumps(result,ensure_ascii=False),flush=True)
