import bpy,struct,json,sys,math
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parent/'out'
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_FieldHut_v002.blend'))
bpy.context.view_layer.update()
metrics={}
for ob in bpy.context.scene.objects:
 if ob.type!='MESH':continue
 me=ob.data
 a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);a=a.reshape(-1,3)
 lo=a.min(0);hi=a.max(0)
 assert abs(lo[2])<1e-5 and np.max(abs((hi+lo)[:2]))<1e-5
 assert np.isfinite(a).all()
 assert tuple(ob.scale)==(1,1,1)
 if ob.name.endswith('LOD0'):assert len(me.loop_triangles)<={'QF01a':30000,'QF01b':30000,'QF02a':25000,'QF02b':25000,'QF02c':10000}[ob.name[:5]]
 assert ob.hide_render==ob.name.endswith('LOD1')
 tex=np.empty(len(me.loops)*2,'f')
 me.uv_layers.active.data.foreach_get('uv',tex)
 assert np.isfinite(tex).all() and tex.min()>=0 and tex.max()<=1
 coords=tex.reshape(-1,2)
 idx=np.array([list(t.loops) for t in me.loop_triangles])
 a,b,c=np.moveaxis(coords[idx],1,0)
 p=b-a;q=c-a
 area=np.abs(p[:,0]*q[:,1]-p[:,1]*q[:,0])
 assert area.min()>1e-13
 assert all(t.area>1e-12 for t in me.loop_triangles)
 metrics[ob.name]=(len(me.loop_triangles),np.array(ob.dimensions))
 print(ob.name,metrics[ob.name],len(me.materials),area.min(),flush=True)
assert len(metrics)==10
for im in bpy.data.images:
 if im.name.startswith('T_QF_'):
  assert im.packed_file and tuple(im.size)==(2048,2048)
  print('packed',im.name,im.colorspace_settings.name)
if 'sheets' in sys.argv:
 sys.dont_write_bytecode=True
 sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
 import review_shots,inspect
 # Scale the diagnostic wire thickness to the finest stalks.
 code=inspect.getsource(review_shots.run).replace("wire_t = _bounds(obs)[1] * 0.006","wire_t = 0.00018")
 exec(code,review_shots.__dict__)
 for mode in ['random','wire']:
  review_shots.run(objects=[o for o in metrics if o.endswith('LOD0')],out=str(out.parent/'.bl-local'/(mode+'.png')),views=['front','three_quarter'],res=700,mode=mode)
files=sorted(out.glob('*_v002.glb'))
assert len(files)==5
for file in files:
 data=file.read_bytes()
 assert struct.unpack_from('<4sII',data,0)==(b'glTF',2,len(data))
 size=struct.unpack_from('<I',data,12)[0]
 g=json.loads(data[20:20+size])
 assert len(g['scenes'])==2 and g['scene']==0
 for i,scene in enumerate(g['scenes']):
  node=g['nodes'][scene['nodes'][0]]
  assert len(scene['nodes'])==1 and node['name']==file.stem[:5]+'_LOD'+str(i)
  assert node.get('translation',[0,0,0])==[0,0,0]
  pr=g['meshes'][node['mesh']]['primitives']
  assert sum(g['accessors'][p['indices']]['count'] for p in pr)==metrics[node['name']][0]*3
  assert all({'POSITION','NORMAL','TEXCOORD_0','TANGENT','COLOR_0'}.issubset(p['attributes']) for p in pr)
 assert len(g['images'])==3
 ma=g['materials'][0]
 pbr=ma['pbrMetallicRoughness']
 assert ma['occlusionTexture']['index']==pbr['metallicRoughnessTexture']['index']
 assert len({ma['normalTexture']['index'],pbr['baseColorTexture']['index'],ma['occlusionTexture']['index']})==3
 if g.get('images'):
  print('texture maps',g['materials'])
  for im in g['images']:
   bv=g['bufferViews'][im['bufferView']]
   embedded=data[28+size+bv.get('byteOffset',0):28+size+bv.get('byteOffset',0)+bv['byteLength']]
   texfile=out/'textures_v002'/(im['name']+'.png')
   if texfile.is_file():print('PNG match',im['name'],embedded==texfile.read_bytes())
   assert struct.unpack_from('>II',data,28+size+bv.get('byteOffset',0)+16)==(2048,2048)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(file))
 assert len([ob for ob in bpy.data.objects if ob.type=='MESH'])==2
 for ob in bpy.data.objects:
  if ob.type=='MESH':
   assert ob.name in metrics
   assert len(ob.data.loop_triangles)==metrics[ob.name][0] and np.max(abs(np.array(ob.dimensions)-metrics[ob.name][1]))<.0001
 print(file.name,'OK',file.stat().st_size,flush=True)
