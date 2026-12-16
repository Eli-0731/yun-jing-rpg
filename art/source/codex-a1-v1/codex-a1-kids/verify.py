import struct,os,json,sys,pathlib
from pathlib import Path
os.chdir(os.path.dirname(os.path.abspath(__file__)))
qa=json.load(open('qa.json'))
for f in sorted(Path('out').glob('*.glb')):
 data=f.read_bytes()
 assert data[:4]==b'glTF'
 size=struct.unpack_from('<I',data,12)[0]
 g=json.loads(data[20:20+size])
 chunk=data[20+size:]
 print(f.name,len(data),[n['name'] for n in g['nodes']],flush=True)
 assert len(g['nodes'])==len(g['meshes'])==2
 assert len(g['materials'])==1
 m=g['materials'][0];p=m['pbrMetallicRoughness']
 def buf(ix):
  v=g['bufferViews'][ix]
  a=v.get('byteOffset',0)+8
  return chunk[a:a+v['byteLength']]
 for role,ref in [('BaseColor',p['baseColorTexture']),('Normal',m['normalTexture']),('ORM',p['metallicRoughnessTexture']),('ORM',m['occlusionTexture'])]:
  im=g['images'][g['textures'][ref['index']]['source']]
  png=buf(im['bufferView'])
  assert struct.unpack_from('>II',png,16)==(2048,2048)
  print(role,len(png),'same',png==Path('out/textures/'+f.stem+'_'+role+'.png').read_bytes())
 for n in g['nodes']:
  assert 'translation' not in n
  mesh=g['meshes'][n['mesh']];prim=mesh['primitives'][0];acc=g['accessors']
  count=acc[prim['indices']]['count']//3
  pos=acc[prim['attributes']['POSITION']]
  assert abs(pos['min'][1])<.000001
  assert count==qa[n['name']]['objects'][n['name']]['tris']
  assert count<=(20000 if f.stem=='LF13' else 8000)
  print(n['name'],count,qa[n['name']]['errors'][:4],qa[n['name']]['warnings'][:3])
 g['scenes']=[{'name':f.stem+'_'+tag,'nodes':[next(i for i,n in enumerate(g['nodes']) if n['name'].endswith(tag))]} for tag in ('LOD0','LOD1')]
 g['scene']=0
 s=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode('utf8');s+=b' '*(-len(s)%4)
 blob=struct.pack('<4sIII4s',b'glTF',2,20+len(s)+len(chunk),len(s),b'JSON')+s+chunk
 if 'split' in sys.argv:f.write_bytes(blob)
 assert f.read_bytes()==blob
assert len(list(Path('out').glob('*.glb')))==6

