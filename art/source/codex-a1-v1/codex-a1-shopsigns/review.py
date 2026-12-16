import bpy,sys,math,os
from mathutils import Vector as V, Matrix
from pathlib import Path
from math import sin,cos,pi
root=Path.cwd();out=root/'out';work=root/'work'
final='final' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(out/'A1_ShopSigns_v001.blend' if final else work/'test.blend'))
s=bpy.context.scene
s.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
for d in p.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';s.cycles.samples=24 if final else 7;s.cycles.use_denoising=True;s.cycles.max_bounces=4
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.resolution_percentage=100 if final else 54
s.render.use_persistent_data=True
s.world=bpy.data.worlds.new('Sky');s.world.color=(.36,.39,.44)
obs=sorted([o for o in s.objects if o.name.endswith('LOD0')],key=lambda o:o.name)
for o in obs:o.hide_render=True
def copy(i,center,scale=1,ang=0,elev=0,target=None):
    orig=obs[i];o=orig.copy();s.collection.objects.link(o);o.hide_render=False
    if target is None:target=sum(map(V,o.bound_box),V())/8
    o.matrix_world=Matrix.Translation(center)@Matrix.Rotation(elev*pi/180,4,'X')@Matrix.Rotation(ang*pi/180,4,'Z')@Matrix.Scale(scale,4)@Matrix.Translation(-V(target))
    return o
def area(c,energy,size,color):
    d=bpy.data.lights.new('Softbox','AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new('Softbox',d);s.collection.objects.link(o);o.location=c;o.rotation_euler=(-V(c)).to_track_quat('-Z','Y').to_euler()
area((-5.6,-3.2,4.9),1050,4,(1,.845,.685));area((4,-3,1.8),219,3.5,(.82,.9,1));area((.8,1.5,4.2),640,3,(1,.88,.66))
cam=bpy.data.cameras.new('Review');cam.type='ORTHO';s.camera=bpy.data.objects.new('Review',cam);s.collection.objects.link(s.camera);s.camera.location=(0,-16,0);s.camera.rotation_euler=(pi/2,0,0)
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,2.7,0),rotation=(pi/2,0,0))
wall=bpy.context.object
mat=bpy.data.materials.new('Backdrop');N=mat.node_tree.nodes;L=mat.node_tree.links
uv=N.new('ShaderNodeTexCoord');sep=N.new('ShaderNodeSeparateXYZ');L.new(uv.outputs['UV'],sep.inputs[0])
r=N.new('ShaderNodeValToRGB');L.new(sep.outputs[1],r.inputs[0]);r.color_ramp.elements[0].color=(.62,.55,.46,1);r.color_ramp.elements[1].color=(.135,.156,.169,1)
e=N.new('ShaderNodeEmission');L.new(r.outputs[0],e.inputs[0]);L.new(e.outputs[0],next(n for n in N if n.type=='OUTPUT_MATERIAL').inputs[0]);wall.data.materials.append(mat)
def shot(name,width,w,h):
    cam.ortho_scale=width;wall.scale=(width*.51,width*.51*h/w,1)
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str((out if final and name in ('check','turn') else work)/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    for o in list(s.objects):
        if o.type=='MESH' and o!=wall and not o.hide_render:bpy.data.objects.remove(o,do_unlink=True)
if 'check' in sys.argv:
    for i,(x,k,a,t) in enumerate([(-3.04,1,-9,5),(-1.54,2,9,4),(-.11,3.55,-13,6),(1.69,2.85,8,4),(3.49,1.38,-16,12)]):copy(i,(x,0,0),k,a,t)
    shot('check',8.42,3400,1870)
if 'turn' in sys.argv:
    for i,a in enumerate([0,-84,180,84]):
        x=[-3.61,-.94,1.47,3.84][i];side=i%2
        copy(0,(x-(.46 if side else .49),0,0),1,a,6)
        copy(4,(x+(.41 if side else .73),0,0),1.42,a,8)
    shot('turn',9.88,3890,1800)
if 'close' in sys.argv:
    for j,(i,c,w,a,e) in enumerate([(0,(.565,-.14,3.115),.825,-9,3),(1,(0,-.06,-.891),.579,15,4),(2,(.024,0,-.39),.501,-19,9),(0,(.067,-.01,3.858),.58,24,15),(3,(0,0,-.598),.843,7,7),(4,(0,0,-2.534),.643,-20,28)]):
        copy(i,(0,0,0),3/w,a,e,c);shot('detail'+str(j),3,1260,1120)
    import numpy as np
    imgs=[bpy.data.images.load(str(work/('detail%d.png'%j))) for j in range(6)]
    w,h=imgs[0].size;gap=8 if final else 4
    a=np.full((h*2+gap,w*3+2*gap,4),.84,dtype='f')
    for j,im in enumerate(imgs):
        x=(j%3)*(w+gap);y=(1-j//3)*(h+gap)
        part=np.empty(w*h*4,dtype='f');im.pixels.foreach_get(part);a[y:y+h,x:x+w]=part.reshape(h,w,4)
    im=bpy.data.images.new('Details',a.shape[1],a.shape[0],alpha=False);im.pixels.foreach_set(a.ravel());im.filepath_raw=str((out if final else work)/'close.png');im.file_format='PNG';im.save()



