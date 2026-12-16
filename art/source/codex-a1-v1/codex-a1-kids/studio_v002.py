import bpy,os,sys,math
from mathutils import Vector as V
from math import *
root=os.path.dirname(os.path.abspath(__file__));os.chdir(root)
out=root+'/out/'
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=out+'A1_Kids_v002.blend')
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=8 if 'fast' in args else 32;sc.cycles.use_denoising=True;sc.cycles.max_bounces=6;sc.cycles.transparent_max_bounces=16
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for d in pref.devices:
 d.use=d.type=='OPTIX'
 if d.use:sc.cycles.device='GPU';print('Render GPU',d.name)
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.world=bpy.data.worlds.new('Warm paper')
sc.world.use_nodes=True;bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.79,.84,.93,1);bg.inputs[1].default_value=.54
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_percentage=100
objs=sorted([o for o in sc.objects if o.name.endswith('LOD0')],key=lambda x:x.name)
for o in objs:o.location=(0,0,0)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0002));floor=bpy.context.object
mat=bpy.data.materials.new('Ivory');mat.use_nodes=True
b=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value=(.53,.467,.377,1);b.inputs['Roughness'].default_value=.94;floor.data.materials.append(mat)
def light(p,w,s,c):
 bpy.ops.object.light_add(type='AREA',location=p)
 o=bpy.context.object;o.data.energy=w;o.data.shape='DISK';o.data.size=s;o.data.color=c;o.rotation_euler=(-V(p)).to_track_quat('-Z','Y').to_euler()
light((-1.6,-1.8,2.9),180,1.65,(1,.89,.76));light((.9,1.4,1.9),105,1.4,(1,.94,.87));light((2,-2,1.2),45,2.4,(.76,.85,1))
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.001
folder=root+'/proofs/v002/';os.makedirs(folder,exist_ok=True)
def shot(group,num,i,az,el,target=None,width=None):
 for j,o in enumerate(objs):o.hide_render=j!=i
 az,el=map(radians,(az,el))
 d=V((cos(el)*sin(az),-cos(el)*cos(az),sin(el)))
 q=d.to_track_quat('Z','Y');cam.rotation_euler=q.to_euler()
 w,h={'check':(1080,805),'close':(1360,945),'turn':(1280,880)}[group]
 if 'fast' in args:w//=2;h//=2
 sc.render.resolution_x=w;sc.render.resolution_y=h
 if not target:
  coords=[q.inverted()@p.co for p in objs[i].data.vertices]
  x,y,z=zip(*coords)
  target=q@V(((min(x)+max(x))*.5,(min(y)+max(y))*.5,0))
  width=max(max(x)-min(x),(max(y)-min(y))*w/h)*1.17
 cam.location=V(target)+d*3
 cam.data.ortho_scale=width
 sc.render.filepath=folder+group+str(num)+'.png'
 bpy.ops.render.render(write_still=True)
if 'check' in args:
 for i,(a,e) in enumerate([(-13,61),(8,50),(-9,46),(11,35),(15,51),(-32,28)]):shot('check',i,i,a,e)
if 'close' in args:
 shot('close',0,0,-21,64,(-.46,-.16,.045),.47)
 shot('close',1,3,-27,29,(-.086,-.017,.069),.233)
 shot('close',4,5,-35,14,(-.245,-.153,.262),.482)
 shot('close',5,5,18,58,(.008,0,.274),.736)
 shot('close',2,3,13,46,(.057,-.004,.014),.243)
 shot('close',3,4,12,57,(.080,.047,.022),.211)
if 'turn' in args:
 for i,(a,e) in enumerate([(0,15),(90,23),(180,22),(270,25)]):shot('turn',i,5,a,e)

if 'horse' in args:
 shot('check',0,0,-13,61)
 shot('close',0,0,-21,64,(-.46,-.16,.045),.47)
if 'refine' in args:
 for i,a,e in [(0,-13,61),(3,11,35),(4,15,51)]:shot('check',i,i,a,e)
 shot('close',0,0,-21,64,(-.46,-.16,.045),.47)
 shot('close',1,3,-27,29,(-.086,-.017,.069),.233)
 shot('close',2,3,13,46,(.057,-.004,.014),.243)
 shot('close',3,4,12,57,(.080,.047,.022),.211)
if 'refresh' in args:
 for i,a,e in [(1,8,50),(3,11,35),(4,15,51)]:shot('check',i,i,a,e)
 shot('close',1,3,-27,29,(-.084,-.02,.062),.212)
