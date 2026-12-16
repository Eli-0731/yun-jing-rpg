import json,struct,bpy,sys,math
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
root=Path.cwd();out=root/'out';work=root/'work';qa=json.loads((work/'qa.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_ShopSigns_v001.blend'))
assert len([im for im in bpy.data.images if im.packed_file])==15
assert len(bpy.context.scene.objects)==10
results=[]
for f in sorted(out.glob('*.glb')):
    k=f.name.split('_')[0]
    buf=f.read_bytes();magic,ver,L,n,typ=struct.unpack_from('<4sIII4s',buf);assert magic==b'glTF' and ver==2 and L==len(buf)
    data=json.loads(buf[20:20+n]);bin=memoryview(buf)[28+n:]
    i,=data['scenes'][0]['nodes'];j,=data['nodes'][i]['extensions']['MSFT_lod']['ids']
    assert len(data['meshes'])==2 and len(data['images'])==3
    mat,=data['materials'];assert mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']==mat['occlusionTexture']['index']
    def stream(i):
        bv=data['bufferViews'][i];a=bv.get('byteOffset',0);return bin[a:a+bv['byteLength']]
    for im in data['images']:
        png=stream(im['bufferView']);assert bytes(png[:4])==b'\x89PNG' and struct.unpack_from('>II',png,16)==(2048,2048)
    for l,idx in enumerate((i,j)):
        node=data['nodes'][idx];name=node['name'];assert not any(t in node for t in ('matrix','translation','scale','rotation'))
        obj=bpy.data.objects[name];a,=data['meshes'][node['mesh']]['primitives'];attr=a['attributes'];assert {'POSITION','TANGENT','NORMAL','TEXCOORD_0'}<=set(attr)
        for q in attr.values():
            b=data['accessors'][q];assert np.isfinite(np.frombuffer(stream(b['bufferView']),'<f4')).all()
        tris=data['accessors'][a['indices']]['count']//3
        pos=data['accessors'][attr['POSITION']];hi=pos['max'];lo=pos['min'];dim=[hi[p]-lo[p] for p in (0,2,1)]
        assert max(abs(a-b) for a,b in zip(obj.dimensions,dim))<.0001
        assert abs(lo[1] if k=='LF06a' else hi[1])<.001
        assert qa[k][l]['pass'] and tris==len(obj.data.polygons) and tris<=(18000 if k=='LF06a' else 15000)
        print('OK',name,tris,dim,flush=True)
        results.append([name,tris,dim])
    assert .315<results[-1][1]/results[-2][1]<.35
assert len(results)==10
(work/'validated.json').write_text(json.dumps(results,indent=2))
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in sorted(out.glob('*.glb')):
    bpy.ops.import_scene.gltf(filepath=str(f))
    obj=next(o for o in bpy.context.scene.objects if o.name==f.stem+'_LOD0')
    assert obj.location.length<.0001
    dims=next(z[2] for z in results if z[0]==obj.name)
    assert max(abs(a-b) for a,b in zip(obj.dimensions,dims))<.0002
    print('ROUNDTRIP',obj.name,len(obj.data.polygons),flush=True)

