import bpy,struct,json,sys
from pathlib import Path
import numpy as np
root=Path.cwd();out=root/'out';wk=root/'work'
stats=json.loads((wk/'metrics.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_Scarecrow_v001.blend'))
ims=[x for x in bpy.data.images if x.source=='FILE' and x.name.startswith('QC01')]
assert len(ims)==3 and all(x.packed_file and tuple(x.size)==(2048,2048) for x in ims)
for name,st in stats.items():
    o=bpy.data.objects[name];me=o.data
    assert not me.validate(verbose=True)
    assert len(me.polygons)==st['tris'] and len(me.materials)==1
    assert st['check']['pass'],st['check']['errors']
    assert min(v.co.z for v in me.vertices)==0
    assert o.scale[:]==(1.,1.,1.)
    print(name,st['tris'],[round(d,4) for d in o.dimensions],flush=True)
for path in sorted(out.glob('*.glb')):
    raw=path.read_bytes();magic,ver,size,sl,typ=struct.unpack_from('<4sIII4s',raw)
    assert magic==b'glTF' and size==len(raw) and ver==2
    data=json.loads(raw[20:20+sl]);bb=memoryview(raw)[28+sl:]
    def chunk(i):
        v=data['bufferViews'][i];off=v.get('byteOffset',0)
        return bb[off:off+v['byteLength']]
    def acc(i):
        a=data['accessors'][i];n=a['count'];k={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
        arr=np.frombuffer(chunk(a['bufferView']),{5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']],count=n*k,offset=a.get('byteOffset',0)).reshape(n,k)
        assert np.isfinite(arr).all()
        return arr
    assert len(data['meshes'])==2 and len(data['images'])==3 and len(data['materials'])==1
    for im in data['images']:
        v=chunk(im['bufferView'])
        assert v[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack_from('>II',v,16)==(2048,2048)
    m=data['materials'][0]
    assert m['occlusionTexture']['index']==m['pbrMetallicRoughness']['metallicRoughnessTexture']['index']
    assert m['doubleSided'] and 'normalTexture' in m
    rid=data['scenes'][0]['nodes'];assert len(rid)==1
    ids=rid+data['nodes'][rid[0]]['extensions']['MSFT_lod']['ids']
    for num,i in enumerate(ids):
        node=data['nodes'][i];assert node['name']==path.stem+'_LOD'+str(num)
        assert node.get('translation',[0,0,0])==[0,0,0]
        prim=data['meshes'][node['mesh']]['primitives'][0]
        a=prim['attributes']
        p,n,uv,col,tan=[acc(a[k]) for k in ['POSITION','NORMAL','TEXCOORD_0','COLOR_0','TANGENT']]
        idx=acc(prim['indices']);st=stats[node['name']]
        assert len(idx)==st['tris']*3 and idx.max()<len(p)
        assert uv.min()>=0 and uv.max()<=1 and abs(p[:,1].min())<.00001
        assert np.allclose(np.ptp(p,axis=0),np.array(st['dims'])[[0,2,1]],atol=.0002)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(path))
    o=bpy.data.objects[path.stem+'_LOD0']
    assert len(o.data.polygons)==stats[o.name]['tris']
    print('VERIFIED',path.name,size,len(o.data.polygons),flush=True)
print('ALL ASSETS VERIFIED')
