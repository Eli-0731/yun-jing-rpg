# Blender-only inspection of the saved meshes. No image assets are synthesized or edited.
import bpy,math,sys
from pathlib import Path
from mathutils import Vector as V
out=Path(__file__).resolve().parent/'out'
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_FieldHut_v002.blend'))
s=bpy.context.scene
items={a.name[:5]:a for a in s.objects if a.name.endswith('LOD0')}
s.render.engine='CYCLES'
s.cycles.samples=18;s.cycles.use_denoising=True
s.cycles.max_bounces=4
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.28
try:
 pref=bpy.context.preferences.addons['cycles'].preferences
 pref.compute_device_type='OPTIX';pref.get_devices()
 for d in pref.devices:d.use=d.type=='OPTIX'
 if any(d.use for d in pref.devices):s.cycles.device='GPU'
except Exception as e:print(e)
s.world=bpy.data.worlds.new('Overcast')
s.world.color=(.50,.55,.64)
def new(data):
 o=bpy.data.objects.new(data.name,data);s.collection.objects.link(o);return o
def light(name,d,power,size,col):
 data=bpy.data.lights.new(name,'SUN')
 data.energy=power;data.angle=size;data.color=col
 o=new(data);o.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler()
light('Afternoon',(-4,-5,7),2.6,.19,(1,.924,.811))
light('Sky',(2,3.5,4.5),1.85,.31,(1,.944,.827))
light('Bounce',(4,-6,1.8),.6,.38,(.76,.88,1))
bpy.ops.mesh.primitive_plane_add(size=270,location=(0,0,-.004))
floor=bpy.context.object
mat=bpy.data.materials.new('Studio sand')
bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs[0].default_value=(.242,.248,.244,1)
bs.inputs['Roughness'].default_value=.98
floor.data.materials.append(mat)
s.camera=cam=new(bpy.data.cameras.new('Survey'))
cam.data.type='ORTHO'
def frame(name,w,h,width,focus,d):
 cam.location=V(focus)+V(d).normalized()*24
 cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=width
 s.render.resolution_x=w;s.render.resolution_y=h
 s.render.filepath=str((out if name in ['check','turn'] else out.parent/'.bl-local')/(name+'_v002.png'))
 assert 'FINISHED' in bpy.ops.render.render(write_still=True)
 print('REVIEW',name,flush=True)
def hide():
 for ob in items.values():ob.hide_render=True
def place(key,x,y,z,angle=0,scale=1):
 ob=items[key];ob.hide_render=False;ob.location=(x,y,z)
 ob.rotation_euler.z=math.radians(angle);ob.scale=(scale,)*3
 return ob
shots=sys.argv[sys.argv.index('--')+1:]
if 'check' in shots:
 hide()
 for key,x,angle in zip(sorted(items),[-6.79,-3.06,1.27,5.53,8.2],[-24,17,-12,13,-13]):
  place(key,x,0,0,angle)
 frame('check',4200,1180,18.95,(.28,0,1.68),(0,-1,.41))
if 'turn' in shots:
 hide();floor.location.z=-.004
 main=place('QF01a',-5.49,0,0)
 for i in range(1,4):
  cp=main.copy();s.collection.objects.link(cp);cp.location.x+=i*3.66;cp.rotation_euler.z=-i*math.pi/2
 frame('turn',3800,1220,14.72,(0,0,1.73),(0,-1,.19))
if 'close' in shots:
 import numpy as np
 for ob in list(s.objects):
  if ob.type=='MESH' and ob!=floor:ob.hide_render=True
 place('QF01a',0,0,0)
 frame('eave',1550,1050,1.05,(.78,-1.34,2.718),(.18,-1,.33))
 light('Raking light',(-.64,1,.32),2.05,.42,(1,.91,.77))
 frame('mat',1550,820,.559,(.12,.806,1.97),(.074,1,.017))
 bpy.data.objects['Raking light'].hide_render=True
 hide()
 rack=place('QF02a',0,0,0)
 frame('fold',1550,1050,1.12,(-1.89,-.417,.523),(-.21,-1,.162))
 me=rack.data
 seeds=[p.center.copy() for p in me.polygons if me.uv_layers[0].data[p.loop_start].uv.x>.75 and me.uv_layers[0].data[p.loop_start].uv.y>.5 and p.center.z<.48]
 focus=min(seeds,key=lambda p:p.y)
 cluster=[p for p in seeds if (p-focus).length<.065]
 focus=sum(cluster,V())/len(cluster)
 print('ear',focus,flush=True)
 frame('grains',1550,820,.171,focus,(-.23,-1,.201))
 sheet=np.full((1878,3108,4),.137,'f');sheet[:,:,3]=1
 for key,x,y in [('eave',0,828),('mat',0,0),('fold',1558,828),('grains',1558,0)]:
  im=bpy.data.images.load(str(out.parent/'.bl-local'/(key+'_v002.png')))
  w,h=im.size
  buf=np.empty(w*h*4,'f');im.pixels.foreach_get(buf)
  sheet[y:y+h,x:x+w]=buf.reshape(h,w,4)
 im=bpy.data.images.new('Details',width=3108,height=1878,alpha=False)
 im.pixels.foreach_set(sheet.ravel());im.filepath_raw=str(out/'close_v002.png');im.file_format='PNG';im.save()
