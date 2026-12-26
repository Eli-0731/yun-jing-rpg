# 從存檔補拍：python bl.py <log> -b scene/v16/A2_scene.blend -P resh.py -- 名稱:x,y,高:tx,ty,tz:焦距 …
import bpy,sys
from mathutils import Vector
sc=bpy.context.scene; G=bpy.data.objects['A2_Ground']; dg=bpy.context.evaluated_depsgraph_get()
def gz(x,y): h,p,*_=G.ray_cast(Vector((x,y,200)),Vector((0,0,-1))); return p.z
p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
for d in p.devices: d.use=d.type!='CPU'
sc.cycles.device='GPU'
for o in bpy.data.objects:
    if o.instance_collection and any(k in o.instance_collection.name for k in ('_EG','_SC','_DK')): print('POS',o.instance_collection.name,[round(v,2) for v in o.location],'ground',round(gz(o.location.x,o.location.y),2),flush=True)
for a in sys.argv[sys.argv.index('--')+1:]:
    n,l,t,f=a.split(':'); l=[float(v) for v in l.split(',')]; t=[float(v) for v in t.split(',')]; c=bpy.data.objects.new(n,bpy.data.cameras.new(n)); sc.collection.objects.link(c); c.location=(l[0],l[1],gz(l[0],l[1])+l[2]); c.data.lens=float(f); c.data.clip_end=4000
    c.rotation_euler=(Vector((t[0],t[1],gz(t[0],t[1])+t[2]))-c.location).to_track_quat('-Z','Y').to_euler(); sc.camera=c; sc.render.filepath='D:/chengtian/4-素材與快取/a2-plan/scene/v16/'+n+'.png'; bpy.ops.render.render(write_still=True); print('RESH',n,flush=True)
