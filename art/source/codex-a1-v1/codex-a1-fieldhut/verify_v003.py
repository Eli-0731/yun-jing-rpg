import bpy,sys,hashlib,inspect
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
import qa_check
out=Path(__file__).resolve().parent/'out'
def hut_signatures():
 result={}
 for ob in bpy.context.scene.objects:
  if not ob.name.startswith('QF01'):continue
  me=ob.data
  h=hashlib.sha256()
  for coll,attr,count,typ in [(me.vertices,'co',3,'f'),(me.loops,'vertex_index',1,'i'),(me.polygons,'loop_total',1,'i'),(me.uv_layers.active.data,'uv',2,'f'),(me.color_attributes['Tint'].data,'color',4,'f'),(me.polygons,'use_smooth',1,bool)]:
   arr=np.empty(len(coll)*count,typ);coll.foreach_get(attr,arr);h.update(arr.tobytes())
  result[ob.name]=h.hexdigest(),tuple(map(tuple,ob.matrix_world)),me.materials[0].name,ob.hide_render
 for im in bpy.data.images:
  if im.name.startswith('T_QF_'):result[im.name]=hashlib.sha256(im.packed_file.data).hexdigest()
 return result
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_FieldHut_v002.blend'))
approved=hut_signatures()
src=Path(__file__).with_name('verify_v002.py').read_text('utf-8-sig').replace('v002','v003')
src=src.replace("startswith('T_QF_')","startswith(('T_QF_','T_Rice_'))").replace("if o.endswith('LOD0')","if o.startswith('QF02') and o.endswith('LOD0')").replace("mode+'.png'","mode+'_v003.png'").replace('len(files)==5','len(files)==3')
exec(src[:src.index("if 'sheets'")])
assert approved==hut_signatures() and len(approved)==7
print('MATCH both huts LOD0+1 geometry, UV, tint, placement and packed images')
def trace(frame,event,arg):
 if event=='call' and frame.f_code.co_name=='_describe':
  vals=frame.f_back.f_locals
  for i,j in frame.f_locals['pairs']:
   print('PAIR',[[tuple(round(x,5) for x in vals['verts'][k]) for k in vals['tris'][t]] for t in (i,j)])
for ob in bpy.context.scene.objects:
 if not ob.name.startswith('QF02'):continue
 assert 10<=min(ob['Panicles per sheaf'])<=max(ob['Panicles per sheaf'])<=20
 assert set(ob['Grains by panicle'])=={30,33,36,39}
 assert sum(ob['Grains by panicle'])==ob['Grains']
 if 'trace' in sys.argv:sys.setprofile(trace)
 res=qa_check.run(objects=[ob.name],profile='game',eps=.000001,tol=.005,uv=False)
 sys.setprofile(None)
 print('QA',ob.name,res['pass'],res['warnings'],res['errors'],flush=True)
 if 'trace' not in sys.argv:assert res['pass']
tail=src[src.index("if 'sheets'"):]
tail=tail.replace("print('texture maps',g['materials'])","assert ma['alphaMode']=='MASK' and ma['alphaCutoff']==.36 and ma['doubleSided']")
tail=tail.replace("if texfile.is_file():print('PNG match',im['name'],embedded==texfile.read_bytes())","print('PNG',im['name'],len(embedded),flush=True);assert embedded==texfile.read_bytes()")
exec(tail)
