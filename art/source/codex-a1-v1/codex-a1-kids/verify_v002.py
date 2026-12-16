import struct,os,json,sys,pathlib
from pathlib import Path
os.chdir(os.path.dirname(os.path.abspath(__file__)))
qa=json.load(open('qa_v002.json'))
for f in sorted(Path('out').glob('*_v002.glb')):
 data=f.read_bytes()
 assert data[:4]==b'glTF'
 size=struct.unpack_from('<I',data,12)[0]
 g=json.loads(data[20:20+size])
 chunk=data[20+size:]
 print(f.name,len(data),[n['name'] for n in g['nodes']],flush=True)
 assert len(g['nodes'])==len(g['meshes'])==2
 assert len(g['materials'])==(2 if f.stem=='LF12d_v002' else 1)
 def buf(ix):
  v=g['bufferViews'][ix]
  a=v.get('byteOffset',0)+8
  return chunk[a:a+v['byteLength']]
 for m in g['materials']:
  p=m['pbrMetallicRoughness'];stem=m['name'].split(' |')[0]
  if stem.endswith('Plumes'):assert m['alphaMode']=='BLEND' and m['doubleSided']
  for role,ref in [('BaseColor',p['baseColorTexture']),('Normal',m['normalTexture']),('ORM',p['metallicRoughnessTexture']),('ORM',m['occlusionTexture'])]:
   im=g['images'][g['textures'][ref['index']]['source']]
   png=buf(im['bufferView'])
   assert struct.unpack_from('>II',png,16)==(2048,2048)
   if stem.endswith('Plumes') and role=='BaseColor':assert png[25]==6
   assert png==Path('out/textures_v002/'+stem+'_'+role+'.png').read_bytes(),(stem,role)
  print(stem,'2K embedded PNG verified')
 for n in g['nodes']:
  assert 'translation' not in n
  mesh=g['meshes'][n['mesh']];prim=mesh['primitives'];acc=g['accessors']
  assert len(prim)==len(g['materials'])
  count=sum(acc[q['indices']]['count']//3 for q in prim)
  assert abs(min(acc[q['attributes']['POSITION']]['min'][1] for q in prim))<.000001
  for q in prim:
   assert set(['POSITION','TANGENT','NORMAL','TEXCOORD_0'])<=q['attributes'].keys()
   positions=acc[q['attributes']['POSITION']]
   assert all(acc[j]['count']==positions['count'] for j in q['attributes'].values())
   ix=acc[q['indices']]
   assert max(struct.unpack('<'+str(ix['count'])+{5121:'B',5123:'H',5125:'I'}[ix['componentType']],buf(ix['bufferView'])))<positions['count']
  assert qa[n['name']]['pass']
  assert count==qa[n['name']]['objects'][n['name']]['tris']
  assert count<=(20000 if f.stem=='LF13_v002' else 8000)
  print(n['name'],count,qa[n['name']]['errors'][:4],qa[n['name']]['warnings'][:3])
 g['scenes']=[{'name':f.stem+'_'+tag,'nodes':[next(i for i,n in enumerate(g['nodes']) if n['name'].endswith(tag))]} for tag in ('LOD0','LOD1')]
 g['scene']=0
 s=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode('utf8');s+=b' '*(-len(s)%4)
 blob=struct.pack('<4sIII4s',b'glTF',2,20+len(s)+len(chunk),len(s),b'JSON')+s+chunk
 if 'split' in sys.argv:f.write_bytes(blob)
 assert f.read_bytes()==blob
assert len(list(Path('out').glob('*_v002.glb')))==6
