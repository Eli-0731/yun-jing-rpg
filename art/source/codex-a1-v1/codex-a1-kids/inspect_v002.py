import bpy,os,sys,bmesh
sys.dont_write_bytecode=True
sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
import qa_check,review_shots
root=os.path.dirname(os.path.abspath(__file__));os.chdir(root)
bpy.ops.wm.open_mainfile(filepath=root+'/out/A1_Kids_v002.blend')
sc=bpy.context.scene
for c in bpy.data.collections:c.hide_viewport=False
bpy.context.view_layer.update()
for o in list(sc.objects):
 assert not o.data.validate(verbose=True)
 assert all(t.image.packed_file for m in o.data.materials for t in m.node_tree.nodes if t.type=='TEX_IMAGE')
 if o.name.startswith('LF12d'):
  for i in range(2):
   tmp=o.copy();tmp.data=o.data.copy();sc.collection.objects.link(tmp)
   bm=bmesh.new();bm.from_mesh(tmp.data)
   bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=i],context='FACES')
   bm.to_mesh(tmp.data);bm.free()
   bpy.context.view_layer.update()
   report=qa_check.run(objects=[tmp.name],profile='game',eps=.000003,tol=.0025)
   stats=report['objects'][tmp.name]
   print('UV',o.name,i,stats['tris'],stats['uv_zero_area_faces'],stats['uv_overlap_pct'],stats['boundary_edges'],flush=True)
   bpy.data.objects.remove(tmp,do_unlink=True)
if 'test' in sys.argv:
 o=bpy.data.objects['LF12a_LOD0']
 for n in (.35,.33,.32,.36,.325,.34):
  tmp=o.copy();tmp.data=o.data.copy();sc.collection.objects.link(tmp)
  bpy.ops.object.select_all(action='DESELECT');tmp.select_set(True);bpy.context.view_layer.objects.active=tmp
  d=tmp.modifiers.new('Distance','DECIMATE');d.ratio=n;d.use_collapse_triangulate=True
  bpy.ops.object.modifier_apply(modifier=d.name)
  tmp.data.validate()
  bpy.context.view_layer.update()
  report=qa_check.run(objects=[tmp.name],profile='game',eps=.000003,tol=.0025)
  print(n,report['errors'],report['warnings'],flush=True)
  bpy.data.objects.remove(tmp,do_unlink=True)
if 'review' in sys.argv:
 for mode in ('random','wire'):
  review_shots.run(objects=[o.name for o in sc.objects if o.name.endswith('LOD0')],views=['top','three_quarter'],out=root+'/proofs/v002/'+mode+'.png',mode=mode,res=640)
