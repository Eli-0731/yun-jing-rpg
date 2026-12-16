import bpy,os,sys,json,numpy as np
sys.dont_write_bytecode=True
root=os.path.dirname(os.path.abspath(__file__));os.chdir(root);sys.path.insert(0,root)
import forms_v002 as g,patina_v002 as patina,plumes_v002,shutil
from forms_v002 import sc,out,names,qa_check
from mathutils import Vector as V
args=sys.argv[sys.argv.index('--')+1:]
bpy.context.preferences.filepaths.save_version=0
sc.unit_settings.system='METRIC'
def material(name,ims):
 m=bpy.data.materials.new(name+' | Aged');m.use_nodes=True
 n=m.node_tree.nodes;l=m.node_tree.links
 b=next(x for x in n if x.type=='BSDF_PRINCIPLED')
 b.location=(280,200)
 next(x for x in n if x.type=='OUTPUT_MATERIAL').location=(590,200)
 col,nor,orm=[n.new('ShaderNodeTexImage') for i in range(3)]
 for i,(x,im) in enumerate(zip([col,nor,orm],ims)):
  x.image=im;x.location=(-610,500-310*i)
 nm=n.new('ShaderNodeNormalMap');nm.location=(-150,100)
 sep=n.new('ShaderNodeSeparateColor');sep.location=(-265,-180)
 l.new(col.outputs[0],b.inputs[0]);l.new(nor.outputs[0],nm.inputs['Color']);l.new(nm.outputs[0],b.inputs['Normal'])
 l.new(orm.outputs[0],sep.inputs[0]);l.new(sep.outputs[1],b.inputs['Roughness']);l.new(sep.outputs[2],b.inputs['Metallic'])
 group=bpy.data.node_groups.get('glTF Material Output')
 if not group:
  group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
 node=n.new('ShaderNodeGroup');node.node_tree=group;node.location=(0,-350);l.new(sep.outputs[0],node.inputs[0])
 if name.endswith('Plumes'):
  l.new(col.outputs['Alpha'],b.inputs['Alpha']);m.surface_render_method='DITHERED'
  m.use_backface_culling=False
 return m
def select(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def lod(o,ratio=.32):
 obj=o.copy();obj.data=o.data.copy();obj.name=o.name.replace('LOD0','LOD1');obj.data.name=obj.name;sc.collection.objects.link(obj)
 select(obj)
 if o.name.startswith('LF12d'):
  import bmesh
  bm=bmesh.new();bm.from_mesh(obj.data)
  remove=[]
  remaining=set(bm.verts)
  while remaining:
   part=[remaining.pop()]
   for v in part:
    for e in v.link_edges:
     other=e.other_vert(v)
     if other in remaining:part.append(other);remaining.remove(other)
   if (len(part)==8 and max(v.co.z for v in part)<.0015) or len(part)==12:remove.extend(part)
  bmesh.ops.delete(bm,geom=remove,context='VERTS')
  bm.to_mesh(obj.data);bm.free()
 d=obj.modifiers.new('Distance','DECIMATE');d.ratio=.346 if o.name.startswith("LF13") else (.36 if o.name.startswith('LF12d') else (ratio if o.name.startswith('LF12a') else .335));d.use_collapse_triangulate=True
 bpy.ops.object.modifier_apply(modifier=d.name)
 if obj.name.startswith('LF13') or obj.name.startswith('LF12d'):
  import bmesh
  bm=bmesh.new();bm.from_mesh(obj.data)
  left=set(bm.verts)
  while left:
   part=[left.pop()]
   for v in part:
    for e in v.link_edges:
     other=e.other_vert(v)
     if other in left:part.append(other);left.remove(other)
   a=np.array([v.co[:] for v in part])
   bottom=a[:,2].min();top=a[:,2].max()
   if obj.name.startswith('LF13') and .035<bottom<.062 and .12<top<.136:
    for v in part:
     if v.co.z>.122:v.co.z=.125
   if obj.name.startswith('LF12d') and .001<bottom<.006 and top<.010 and np.ptp(a[:,0])>.026:
    for v in part:v.co.z+=.00012
  bm.to_mesh(obj.data);bm.free()
 pts=np.array([v.co[:] for v in obj.data.vertices]);cen=(pts.max(0)+pts.min(0))/2;cen[2]=pts[:,2].min()
 for v in obj.data.vertices:v.co-=V(cen)
 obj.data.update()
 if obj.data.validate(verbose=True):print('Cleaned mesh attributes',obj.name,flush=True)
 assert not obj.data.validate(verbose=True)
 return obj
def bakeAO(o,im):
 # static contact shadowing of this prop alone, in atlas space
 select(o)
 for other in sc.objects:other.hide_render=other!=o
 m=o.data.materials[0];n=m.node_tree.nodes
 buf=bpy.data.images.new('AO',2048,2048,alpha=False);buf.colorspace_settings.name='Non-Color'
 t=n.new('ShaderNodeTexImage');t.image=buf;n.active=t
 sc.render.engine='CYCLES';sc.cycles.samples=16
 sc.render.bake.margin_type='EXTEND';sc.render.bake.margin=5
 bpy.ops.object.bake(type='AO')
 a=np.empty(2048*2048*4,'f');buf.pixels.foreach_get(a)
 b=np.empty_like(a);im.pixels.foreach_get(b)
 b[::4]*=.36+.64*a[::4]
 im.pixels.foreach_set(b);im.update();im.save()
 n.remove(t);bpy.data.images.remove(buf)
 for other in sc.objects:other.hide_render=False
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for d in pref.devices:
 d.use=d.type=='OPTIX'
 if d.use:sc.cycles.device='GPU'
qa={}
dest=out+'textures_v002/';os.makedirs(dest,exist_ok=True)
c0,c1=[bpy.data.collections.new(s) for s in ['01   •   LOD0','02   •   LOD1']]
for c in [c0,c1]:sc.collection.children.link(c)
for idx,(name,fn) in enumerate(zip(names,g.funcs)):
 g.random.seed(42);g.init();fn();g.boxes=g.pack();o=g.make(name+'_LOD0')
 if name=='LF12b':
  for s in ['BaseColor','Normal','ORM']:shutil.copyfile(out+'textures/'+name+'_'+s+'.png',dest+name+'_'+s+'.png')
 if name=='LF12b' or ('reuse' in args and name not in args):
  ims=[bpy.data.images.load(dest+name+'_'+s+'.png') for s in ['BaseColor','Normal','ORM']]
  for im in ims[1:]:im.colorspace_settings.name='Non-Color'
 else:ims=patina.bake(name,g.charts,g.boxes,dest)
 o.data.materials.append(material(name,ims))
 if name!='LF12b' and 'ao' in args and ('reuse' not in args or name in args):bakeAO(o,ims[2])
 if name=='LF12d':
  if 'reuse' in args and name not in args:
   aux=[bpy.data.images.load(dest+name+'_Plumes_'+s+'.png') for s in ['BaseColor','Normal','ORM']]
   for im in aux[1:]:im.colorspace_settings.name='Non-Color'
  else:aux=plumes_v002.bake(dest)
  plumes_v002.assign(g,o,material(name+'_Plumes',aux))
  ims.extend(aux)
 for im in ims:im.pack()
 lo=lod(o)
 if name=='LF12a':
  for ratio in [.318,.322,.315,.31,.33,.34]:
   bpy.context.view_layer.update()
   check=qa_check.run(objects=[lo.name],profile='game',eps=.000003,tol=.0025)
   if not check['errors'] and not check['warnings']:break
   mesh=lo.data;bpy.data.objects.remove(lo,do_unlink=True);bpy.data.meshes.remove(mesh)
   lo=lod(o,ratio)
 bpy.context.view_layer.update()
 for obj,coll in zip([o,lo],[c0,c1]):
  sc.collection.objects.unlink(obj);coll.objects.link(obj)
  bpy.context.view_layer.update()
  res=qa_check.run(objects=[obj.name],profile='game',eps=.000003,tol=.0025)
  res['size']=list(obj.dimensions);qa[obj.name]=res
  print(obj.name,len(obj.data.polygons),res['errors'][:5],res['warnings'][:3],flush=True)
 if 'preview' not in args:
  select(o);lo.select_set(True)
  assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=out+name+'_v002.glb',export_format='GLB',use_selection=True,export_tangents=True,export_yup=True,export_extras=True)
 for obj in (o,lo):obj.location=[(-.52,.59,0),(-.75,.09,0),(.37,.49,0),(-.86,-.33,0),(-.45,-.35,0),(.37,-.47,0)][idx]
c1.hide_viewport=True;c1.hide_render=True
bpy.ops.object.select_all(action='DESELECT')
with open('qa_v002.json','w') as f:json.dump(qa,f,indent=1)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.region_3d.view_distance=2.9;sp.region_3d.view_location=(0,0,.08);sp.clip_start=.002
  sp.shading.color_type='TEXTURE';sp.shading.light='STUDIO';sp.overlay.show_floor=False;sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False
bpy.ops.wm.save_as_mainfile(filepath=out+'A1_Kids_v002.blend',compress=True)
