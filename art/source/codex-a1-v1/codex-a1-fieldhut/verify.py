import bpy,struct,json,sys,math
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parent/'out'
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_FieldHut_v001.blend'))
bpy.context.view_layer.update()
metrics={}
for ob in bpy.context.scene.objects:
 if ob.type!='MESH':continue
 me=ob.data
 a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);a=a.reshape(-1,3)
 lo=a.min(0);hi=a.max(0)
 assert abs(lo[2])<1e-5 and np.max(abs((hi+lo)[:2]))<1e-5
 assert np.isfinite(a).all()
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
 metrics[ob.name]=(len(me.loop_triangles),np.array(ob.dimensions))
 print(ob.name,metrics[ob.name],len(me.materials),sum(1 for f in me.polygons if f.material_index==7)//6,flush=True)
for file in sorted(out.glob('*.glb')):
 data=file.read_bytes()
 assert struct.unpack_from('<4sII',data,0)==(b'glTF',2,len(data))
 size=struct.unpack_from('<I',data,12)[0]
 g=json.loads(data[20:20+size])
 assert len(g['scenes'])==2 and g['scene']==0
 for i,scene in enumerate(g['scenes']):
  node=g['nodes'][scene['nodes'][0]]
  assert len(scene['nodes'])==1 and node['name']==file.stem+'_LOD'+str(i)
  assert node.get('translation',[0,0,0])==[0,0,0]
  pr=g['meshes'][node['mesh']]['primitives']
  assert sum(g['accessors'][p['indices']]['count'] for p in pr)==metrics[node['name']][0]*3
  assert all({'POSITION','NORMAL','TEXCOORD_0','TANGENT','COLOR_0'}.issubset(p['attributes']) for p in pr)
 if g.get('images'):
  print('texture maps',g['materials'])
  for im in g['images']:
   bv=g['bufferViews'][im['bufferView']]
   assert struct.unpack_from('>II',data,28+size+bv.get('byteOffset',0)+16)==(2048,2048)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(file))
 for ob in bpy.data.objects:
  if ob.type=='MESH':
   assert ob.name in metrics
   assert len(ob.data.loop_triangles)==metrics[ob.name][0] and np.max(abs(np.array(ob.dimensions)-metrics[ob.name][1]))<.0001
 print(file.name,'OK',file.stat().st_size,flush=True)

