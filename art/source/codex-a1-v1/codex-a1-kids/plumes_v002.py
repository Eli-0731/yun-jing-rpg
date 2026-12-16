import bpy, numpy as np, os
from math import tau
from patina_v002 import clip,mix
# A separate atlas keeps the translucent barb edges out of the opaque draw call.
def plume(k):
 rng=np.random.default_rng(550+k)
 u,v=np.meshgrid((np.arange(2020,dtype='f')+.5)/2020,(np.arange(324,dtype='f')+.5)/324)
 x=(v-.5)*2
 q=abs(x);side=np.sign(x)
 def signal(t,count,phase=0):
  field=rng.normal(size=count+5)
  return np.interp(clip(t+phase)*count,np.arange(count+5),field).astype('f')
 # Trace from each sample back to its barb's root. Coarser splits pass through
 # groups of barbs. Near the calamus the fibres are long and disordered.
 down=clip((.415-u)*5)
 line=u-(.132+.084*down)*q+.029*q*q+.013*q*np.sin(12*u+k+side)
 line+=q*(.0017+.004*down)*np.sin(82*line+7*q+side*4+k)
 line+=down*q*.0029*np.sin(136*u+20*q+side)
 branch=line+.0014*signal(line,70)*q
 phase=(branch+.27*side)*[166,189,196,174,159,174][k]+signal(branch,110)*.14
 fibre=abs((phase%1)-.5)*2
 edge=signal(line,198)*.036+signal(line,86)*.027+signal(line,29)*.021
 width=(.89+.07*side*np.sin(k+3*u))*np.maximum(.00001,np.sin(np.pi*clip((u-.076)/.914)**1.26))**.55
 width*=1-.46*clip((u-.71)*3.45)
 width+=edge*(1+1.9*down)+.08*down
 splits=u*0
 for hand in (-1,1):
  for j in range(17):
   root=rng.uniform(.18,.905)
   deep=rng.uniform(.28,.83);span=rng.uniform(.00095,.0051)
   gap=clip((q-deep)*4)*clip((span*(q+.22)-abs(branch-root))*840)
   splits=np.maximum(splits,gap*(side==hand))
 coverage=clip((width-q)*49)*clip((line-.071)*65)*clip((.991-u)*210)
 coverage*=1-splits
 ends=clip(q/np.maximum(.08,width))
 tufts=clip(.61+.32*signal(line,179)+.18*signal(line,70))
 coverage*=clip((1-fibre)*4.5+.72-ends**3*.95-down*.84)
 coverage*=1-down*(1-tufts)*.99
 coverage*=clip((1-q)*50)
 core=clip(((.031*(1-u)**.69+.003)-q)*260)*clip((.99-u)*115)
 alpha=np.maximum(coverage,core)
 root,tip=[([127,58,27],[61,27,14]),([65,68,40],[20,38,27]),([134,75,31],[64,31,13]),([92,58,31],[27,44,31]),([153,97,40],[99,47,20]),([122,58,25],[60,26,15])][k]
 c=mix(np.array(root),tip,clip((u-.37)*1.8))
 c=mix(c,[160,132,93],down*.79)
 shadow=clip(np.sin(28*line+side*.26+k+signal(line,38)*.22)-.16)*.24
 glint=clip(np.cos(q*5.42+u*5.8+k)+.16)*.14
 c=c*(1-shadow+glint+.08*side+.25*(.5-fibre)+.076*signal(branch,185)-.13*q)[...,None]
 c=mix(c,[177,136,85],core*.84)
 height=.23*(1-fibre)+core*.62+signal(branch,201)*.034
 dx,dy=np.gradient(height)
 n=np.stack([-dx,-dy,np.ones_like(u)],axis=2)
 n=.5+.5*n/np.linalg.norm(n,axis=2,keepdims=True)
 orm=np.stack([.96+u*0,.63+.16*down+.08*fibre,u*0],axis=2)
 return np.dstack((clip(c/255),alpha)),n,orm
def bake(dest):
 maps=[np.ones((2048,2048,4),'f') for _ in range(3)]
 maps[0][:]=(.23,.14,.08,0);maps[1][:]=(.5,.5,1,1);maps[2][:]=(1,.69,0,1)
 for k in range(6):
  y=10+340*k
  for a,b in zip(maps,plume(k)):
   a[y:y+324,14:2034,:b.shape[2]]=b
 ims=[]
 for i,(a,role) in enumerate(zip(maps,['BaseColor','Normal','ORM'])):
  im=bpy.data.images.new('LF12d_Plumes_'+role,2048,2048,alpha=i==0)
  im.colorspace_settings.name='Non-Color' if i else 'sRGB'
  im.alpha_mode='STRAIGHT'
  im.pixels.foreach_set(a.ravel());im.update()
  im.filepath_raw=dest+im.name+'.png';im.file_format='PNG';im.save()
  ims.append(im)
 return ims
def assign(g,o,mat):
 o.data.materials.append(mat)
 uv=o.data.uv_layers.active.data
 cells=[(int(m[-1]),*g.boxes[i]) for i,(_,_,m) in enumerate(g.charts) if str(m).startswith('plume')]
 count=0
 for f in o.data.polygons:
  x,y=uv[f.loop_start].uv*2048
  for k,a,b,w,h in cells:
   if a-.1<=x<=a+w+.1 and b-.1<=y<=b+h+.1:
    f.material_index=1;count+=1
    for j in f.loop_indices:
     xx,yy=uv[j].uv*2048
     uv[j].uv=((14+2020*(xx-a)/w)/2048,(10+340*k+324*(yy-b)/h)/2048)
    break
 assert count==480,count
