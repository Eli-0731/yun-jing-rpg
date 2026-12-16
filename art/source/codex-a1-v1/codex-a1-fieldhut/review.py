# Blender-only inspection of the saved meshes. No image assets are synthesized or edited.
import bpy,math,sys
from pathlib import Path
from mathutils import Vector as V
out=Path(__file__).resolve().parent/'out'
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_FieldHut_v001.blend'))
s=bpy.context.scene
items={a.name[:5]:a for a in s.objects if a.name.endswith('LOD0')}
s.render.engine='CYCLES'
s.cycles.samples=12;s.cycles.use_denoising=True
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
light('Afternoon',(-4,-5,7),2.6,.19,(1,.889,.715))
light('Sky',(2,3.5,4.5),1.85,.31,(1,.944,.827))
light('Bounce',(4,-6,1.8),.6,.38,(.76,.88,1))
bpy.ops.mesh.primitive_plane_add(size=270,location=(0,0,-.004))
floor=bpy.context.object
mat=bpy.data.materials.new('Studio sand')
bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs[0].default_value=(.295,.292,.271,1)
bs.inputs['Roughness'].default_value=.98
floor.data.materials.append(mat)
s.camera=cam=new(bpy.data.cameras.new('Survey'))
cam.data.type='ORTHO'
def frame(name,w,h,width,focus,d):
 cam.location=V(focus)+V(d).normalized()*24
 cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=width
 s.render.resolution_x=w;s.render.resolution_y=h
 s.render.filepath=str(out/(name+'.png'))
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
 frame('check',3800,1050,18.95,(.28,0,1.68),(0,-1,.41))
if 'close' in shots:
 hide()
 # Offset the two actual meshes for simultaneous macro inspection in a single exposure.
 place('QF01a',-1.341,1.27,-2.62,-9)
 place('QF02a',2.89,.44,-.706,0,1.18)
 floor.location.z=-2.9
 frame('close',2600,1400,2.05,(0,0,-.112),(0,-1,.105))
if 'turn' in shots:
 hide();floor.location.z=-.004
 main=place('QF01a',-5.49,0,0)
 for i in range(1,4):
  cp=main.copy();s.collection.objects.link(cp);cp.location.x+=i*3.66;cp.rotation_euler.z=-i*math.pi/2
 frame('turn',3200,1024,14.72,(0,0,1.73),(0,-1,.19))


