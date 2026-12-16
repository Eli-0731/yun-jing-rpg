import bpy,sys,os
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'ref'))
import ct_mats as ct
out=root/'out'/'textures_v002'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=1
s.render.bake.margin=0
s.render.bake.use_clear=True
W,H=512,1024
def pixels(im):
 a=np.empty((im.size[1],im.size[0],4),np.float32)
 im.pixels.foreach_get(a.ravel())
 return a[:,:,:3].copy()
def wood(i):
 mat=ct.old_wood('CT_farm_'+str(i),'Y',((.103,.085,.051),(.296,.249,.141),(.49,.431,.28)) if i else ((.05,.042,.035),(.171,.153,.129),(.372,.34,.297)),.42 if i else 1)
 bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,0))
 o=bpy.context.object
 for v in o.data.vertices:
  v.co.x*=.48 if i else 1.06
  v.co.y*=2.5
  v.co.z+=i*.4
 o.data.materials.append(mat)
 n=mat.node_tree.nodes
 result=[]
 for typ in ['DIFFUSE','NORMAL']:
  im=bpy.data.images.new('bake',width=W,height=H,float_buffer=True)
  im.colorspace_settings.name='Non-Color'
  t=n.new('ShaderNodeTexImage')
  t.image=im
  n.active=t
  assert 'FINISHED' in bpy.ops.object.bake(type=typ,pass_filter={'COLOR'})
  result.append(pixels(im))
  n.remove(t)
  bpy.data.images.remove(im)
 bpy.data.objects.remove(o,do_unlink=True)
 return result
rng=np.random.default_rng(472)
y,x=np.mgrid[0:H,0:W].astype('f')
def noise(w,h,X=x,Y=y):
 a=rng.standard_normal((h,w)).astype('f')
 u=X*w/W; v=Y*h/H
 i=np.floor(u).astype(int); j=np.floor(v).astype(int)
 f=u-i; g=v-j
 f=f*f*(3-2*f);g=g*g*(3-2*g)
 return ((a[j%h,i%w]*(1-f)+a[j%h,(i+1)%w]*f)*(1-g)+(a[(j+1)%h,i%w]*(1-f)+a[(j+1)%h,(i+1)%w]*f)*g).astype('f')
def rgb(c,l):return np.array(c,dtype='f')*l[:,:,None]
maps=np.zeros((3,2048,2048,3),'f')
for i in range(8):
 fleck=noise(W,H); m=noise(12,19)*.55+noise(36,74)*.33+noise(124,210)*.18
 u=x+noise(5,4)*2.8+noise(12,10)*.68
 grain=noise(159,5,u)+noise(280,25,u)*.6
 fine=noise(440,15,u)
 normal=None
 if i<2:
  C,normal=wood(i)
  print('bake',i,C.mean(),normal.mean(),flush=True)
  h=grain*(.21 if i else .54)+fine*.14+m*.22
  if not i:h-=np.clip(-grain-1.0,0,2)**2*.72
  C*=np.clip(1+.19*h+.065*fleck,.22,1.6)[:,:,None]
  rough=.78 if i else .88
 elif i in (2,3):
  p=(u*.215+noise(52,3)*.14)%1
  reed=np.sin(np.pi*p)**.45
  h=1.15*reed+grain*.22+fine*.13+m*.23+fleck*.045
  C=rgb((.315,.258,.185) if i==2 else (.577,.346,.092),np.clip(.69*reed+.32+noise(48,2,u)*.19+grain*.09+.04*fleck+m*.10,.16,1.32))
  rough=.86
 elif i==4:
  # Split bamboo in a bias 2-over-2 twill. One strip crosses two neighbours before diving.
  a=(x+y*.68+noise(6,9)*.58)/12.8
  b=(x-y*.68+noise(7,11)*.53)/12.8
  up=(np.floor(a)-np.floor(b))%4<2
  f=np.where(up,a,b); g=np.where(up,b,a)
  edge=np.sin(np.pi*(f%1))**.24
  curve=np.sin(np.pi*((np.where(up,b-np.floor(a)+1,a-np.floor(b))%2)*.5))
  fiber=noise(430,10,f*10,g*7)*.055+noise(190,25,f*10,g*7)*.04
  h=1.88*edge+1.32*curve+fiber+.042*fleck
  C=rgb((.425,.335,.193),np.clip(.14+.49*edge+.31*curve+.08*m+.09*up+fiber+noise(53,2,f*10,g*7)*.095,.12,1.42))
  rough=.76
 elif i==5:
  # Longitudinal hemp fibres, broken into softly twisted plies without painted stripes.
  v=x+noise(9,18)*1.6+noise(37,41)*.65+3*np.sin(y*.046+x*.071)
  f=noise(236,16,v)*.26+noise(391,50,v)*.18+noise(68,6,v)*.21
  h=f+.24*m+.09*fleck
  C=rgb((.338,.274,.195),np.clip(.94+.44*f+.14*m+.083*fleck,.23,1.43));rough=.91
 elif i==6:
  v=y+noise(4,8)*1.5
  h=.15*m+.11*fleck+.24*noise(2,110,x,v)
  C=rgb((.168,.078,.045),np.clip(.84+.27*m+.3*h+noise(5,8)*.11,.15,1.65))
  rough=.58+.10*m
 else:
  h=.35*grain+.07*fleck+.34*m
  C=rgb((.81,.538,.178),np.clip(.91+.15*m+.06*grain+.04*fleck,.38,1.2));rough=.72
 dy,dx=np.gradient(h)
 n=np.stack([-dx,-dy,np.ones_like(h)],axis=2)
 if normal is not None:n[:,:,:2]+=(normal[:,:,:2]-.5)*1.1
 n=n/np.linalg.norm(n,axis=2,keepdims=True)
 ao=np.ones_like(h)
 for d in (1,3,7,15):
  for ax in [0,1]:
   ao-=np.maximum(0,(np.roll(h,d,ax)+np.roll(h,-d,ax))*.5-h)*.09/d**.4
 orm=np.stack([np.clip(ao,.38,1),np.clip(rough+.04*fleck+.045*m,.34,.98),0*x],axis=2)
 a=i%4*W;b=i//4*H
 maps[:,b:b+H,a:a+W]=[C,n*.5+.5,orm]
# Bake the common 0-1 atlas through Cycles. Preserve linear inputs in float buffers.
bpy.ops.mesh.primitive_plane_add(size=2)
plane=bpy.context.object
mat=bpy.data.materials.new('QF | procedural relief')
plane.data.materials.append(mat)
nt=mat.node_tree;N=nt.nodes;link=nt.links.new
bs=next(n for n in N if n.type=='BSDF_PRINCIPLED')
surface=next(n for n in N if n.type=='OUTPUT_MATERIAL').inputs[0]
emit=N.new('ShaderNodeEmission')
normal=N.new('ShaderNodeNormalMap')
src=N.new('ShaderNodeTexImage');dst=N.new('ShaderNodeTexImage')
for data,name in zip(maps,['BaseColor','Normal','ORM']):
 raw=bpy.data.images.new(name+'_linear',width=2048,height=2048,float_buffer=True)
 raw.colorspace_settings.name='Non-Color'
 rgba=np.ones((2048,2048,4),'f')
 rgba[:,:,:3]=np.clip(data,0,1)
 raw.pixels.foreach_set(rgba.ravel());raw.update()
 src.image=raw
 im=bpy.data.images.new('T_QF_'+name,width=2048,height=2048,alpha=False)
 im.colorspace_settings.name='sRGB' if name=='BaseColor' else 'Non-Color'
 dst.image=im;N.active=dst
 if name=='Normal':
  link(src.outputs[0],normal.inputs['Color']);link(normal.outputs[0],bs.inputs['Normal']);link(bs.outputs[0],surface)
 else:
  link(src.outputs[0],emit.inputs[0]);link(emit.outputs[0],surface)
 assert 'FINISHED' in bpy.ops.object.bake(type='NORMAL' if name=='Normal' else 'EMIT',normal_space='TANGENT',margin=0)
 im.filepath_raw=str(out/(im.name+'.png'));im.file_format='PNG';im.save()
 a=pixels(im);print('CYCLES',name,a.mean((0,1)),a.std((0,1)),flush=True)
 assert a.std((0,1)).max()>.025
 bpy.data.images.remove(raw)
