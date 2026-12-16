import bpy, numpy as np, sys, os
from math import *
sys.dont_write_bytecode=True
root=os.path.dirname(os.path.abspath(__file__))
os.chdir(root)
sys.path.insert(0,root+'/ref')
import ct_mats as ct
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=2
bpy.ops.mesh.primitive_plane_add(size=1.65)
o=bpy.context.object
mat=ct.old_wood('Old elm','X',ct.WOOD_GREY)
o.data.materials.append(mat)
n,l,b=ct.nodes(mat)
im=bpy.data.images.new('elm',width=1536,height=1536)
t=n.new('ShaderNodeTexImage');t.image=im;n.active=t
bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'})
a=np.empty(1536*1536*4,'f')
im.pixels.foreach_get(a)
a=a.reshape(1536,1536,4)[:,:,0].copy()
print('elm bake',np.percentile(a,[1,50,99]),flush=True)
np.save('elm.npy',a)
bpy.data.objects.remove(o,do_unlink=True)
# Settle an oversized cotton panel over a soft, uneven bolster 
def mesh(name,v,f):
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
 o=bpy.data.objects.new(name,m);sc.collection.objects.link(o);return o
nx,ny=40,22
def grid(fn):
 return mesh('Cotton', [fn(i/nx*2-1,j/ny*2-1) for i in range(nx+1) for j in range(ny+1)],[(k,k+ny+1,k+ny+2,k+1) for i in range(nx) for j in range(ny) for k in [i*(ny+1)+j]])
col=grid(lambda x,y:(x*.55,y*.31,.028*cos(4*x+2*y)+.015*sin(10*y+4*x)+.025*sin(7*x-3*y)))
col.modifiers.new('Pad','COLLISION');col.collision.thickness_outer=.004
o=grid(lambda x,y:(x*.372,y*.198,.123+.015*sin(12*x+2*y)+.01*sin(y*12-x*4)+.005*sin(30*x+8*y)))
c=o.modifiers.new('Drape','CLOTH')
s=c.settings;s.quality=8;s.mass=.19;s.bending_stiffness=.18;s.tension_stiffness=18;s.compression_stiffness=12;s.shear_stiffness=6
s.shrink_min=-.12;c.collision_settings.distance_min=.004
for i in range(1,24):sc.frame_set(i);bpy.context.view_layer.update()
a=np.array([v.co[:] for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]).reshape(nx+1,ny+1,3)
print('drape',a.min((0,1)),a.max((0,1)))
np.save('cloth.npy',a)
