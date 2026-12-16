# Reuse the project Cycles bake. The QF02 atlas dedicates the unused thatch and clay regions to rice.
from pathlib import Path
src=Path(__file__).with_name('bake_v002.py').read_text('utf-8-sig').replace('textures_v002','textures_v003').replace('T_QF_', 'T_Rice_').replace('(.577,.346,.092)','(.482,.421,.275)')
exec(src[:src.index('# Bake the common')])
mask=np.ones((2048,2048),'f')
r=np.random.default_rng(317)
def tile(x0,y0,w,base):
 global X,Y,depth,col,occ
 X,Y=np.meshgrid(np.arange(w,dtype='f'),np.arange(1024,dtype='f'))
 depth=np.full(X.shape,-5,'f')
 col=np.full((*X.shape,3),base,'f')
 occ=np.ones_like(depth)
def paint(sel,z,color,brightness,ao=.93):
 sel=sel & (z>depth)
 depth[sel]=np.broadcast_to(z,X.shape)[sel]
 col[sel]=np.asarray(color)*np.broadcast_to(brightness,X.shape)[sel,None]
 occ[sel]=np.broadcast_to(ao,X.shape)[sel]
def finish(x0,y0,strength):
 valid=depth>-4
 region=np.s_[y0:y0+1024,x0:x0+X.shape[1]]
 mask[region]=valid
 h=np.maximum(depth,0)
 dy,dx=np.gradient(h)
 N=np.stack([-dx*strength,-dy*strength,np.ones_like(h)],axis=-1)
 N/=np.linalg.norm(N,axis=-1,keepdims=True)
 N[~valid]=[0,0,1]
 maps[0][region]=col*r.normal(1,.037,depth.shape)[:,:,None]
 maps[1][region]=N*.5+.5
 maps[2][region]=np.stack((occ,.808+r.normal(0,.03,depth.shape),X*0),axis=-1)
# Per ribbon, six separated longitudinal culms with varying thickness, nodes and tips.
for j in range(4):
 x0=1024+128*j
 tile(x0,0,128,(.42,.373,.235))
 for i in range(6):
  ph=r.uniform(0,6.28)
  t=Y/1024
  xx=X-(12+i*20.6+r.uniform(-3,3)+r.uniform(2,5)*np.sin(9*t+ph)+r.uniform(-10,10)*(t-.5))
  joint=np.abs(Y-r.integers(268,768))
  length=r.uniform(.006,.077)
  top=r.uniform(.922,.998)
  rt=r.uniform(5.3,8.5)*np.minimum(1,np.maximum(0,np.minimum(t-length,top-t)*21)**.52)
  radius=rt*(1+.18*(joint<4))
  dist=xx/np.maximum(.01,radius)
  relief=np.sqrt(np.maximum(0,1-dist**2))
  b=r.uniform(.68,1.15)*(.57+.47*relief+.037*np.sin(xx*2+ph)+.048*np.sin(t*13+ph))*(1-.26*(joint<2))
  paint(abs(xx)<radius,relief*radius*.69,(.547,.475,.284),b,.74+.24*relief)
 finish(x0,0,.77)
def stalk(a,b,rad,bright):
 u,v=b[0]-a[0],b[1]-a[1]
 f=np.clip(((X-a[0])*u+(Y-a[1])*v)/(u*u+v*v),0,1)
 g=((X-a[0]-f*u)**2+(Y-a[1]-f*v)**2)/rad**2
 h=np.sqrt(np.maximum(0,1-g))
 paint(g<1,h*rad*.63,(.43,.368,.185),bright*(.63+.41*h),.89)
# Four distinct panicles. Secondary branches terminate in pointed, ridged husks.
for j,count in enumerate([30,33,36,39]):
 x0=1024+256*j
 tile(x0,1024,256,(.51,.431,.234))
 def center(y):return 128+9*np.sin(y*.008+1.9*j)
 for y in range(0,959,24):stalk((center(y),y),(center(y+24),y+24),5.1-y*.0027,1)
 kernels=[]
 # Vary the grain count, angle and length on each secondary branch.
 groups=[[3,2,4,3,2,4,3,2,3,3],[2,4,3,4,3,3,2,4,3,2,2],
         [3,4,3,2,4,3,4,2,3,4,3],[4,3,4,3,2,4,4,3,3,3,3,2]][j]
 for k,n in enumerate(groups):
  t=k/(len(groups)-1)
  y=334+t*535+r.uniform(-14,14)
  sign=(-1)**(k+j)
  reach=r.uniform(44,89)*(1-.63*t**3)
  a=(center(y),y)
  for i in range(n):
   f=(i+1)/n
   q=(center(y)+sign*reach*(1-(1-f)**1.48)+r.uniform(-4,4),y+f*(n*22+7)+r.uniform(-5,5))
   stalk(a,q,3.02-i*.39,.89)
   a=q
   angle=sign*(r.uniform(.05,.42)+(.28 if i==0 else 0)) if i!=1 or k%3 else -sign*.145
   kernels.append((q,angle))
 kernels.append(((center(957),955),.035))
 assert len(kernels)==count
 for i,(a,phi) in enumerate(kernels):
  L=r.uniform(41,51);rad=r.uniform(8.7,11.4)
  sn,cs=np.sin(phi),np.cos(phi)
  t=((X-a[0])*sn+(Y-a[1])*cs)/L
  cross=((X-a[0])*cs-(Y-a[1])*sn)/rad+.08*np.sin(t*3.14)
  edge=np.sin(np.clip(t,0,1)*np.pi)**.68*(1.16-.32*t)
  h=np.sqrt(np.maximum(0,edge*edge-cross*cross))
  seam=np.exp(-((cross-.24)*12)**2)
  b=(.59+.46*h+.035*np.cos(cross*17)-.10*seam)*r.uniform(.77,1.14)
  if i%3==0:stalk((a[0]+L*.87*sn,a[1]+L*.87*cs),(a[0]+L*1.35*sn,a[1]+L*1.35*cs),.96,.96)
  paint((abs(cross)<edge)&(t>0)&(t<1),3+rad*h-.57*seam+i*.021,(.664,.548,.281),b,.67+.32*h)
 finish(x0,1024,.68)
tail=src[src.index('# Bake the common'):].replace("alpha=False","alpha=(name=='BaseColor')").replace(' im.filepath_raw=',""" if name=='BaseColor':
  rgba[:,:,:3]=pixels(im)
  rgba[:,:,3]=mask
  im.alpha_mode='CHANNEL_PACKED'
  im.pixels.foreach_set(rgba.ravel());im.update()
 im.filepath_raw=""")
exec(tail)
