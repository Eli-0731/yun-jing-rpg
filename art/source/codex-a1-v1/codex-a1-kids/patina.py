import numpy as np
from math import pi,tau
import bpy
elm=np.load('elm.npy')
def clip(x):return np.clip(x,0,1)
def mix(a,b,f):
 if isinstance(f,np.ndarray):f=f[...,None]
 return a*(1-f)+np.asarray(b)*f
def tex(m,W,H,l,b,seed):
 rng=np.random.default_rng(seed)
 u,v=np.meshgrid((np.arange(W,dtype='f')+.5)/W,(np.arange(H,dtype='f')+.5)/H)
 def n(a,b=None):
  if b==None:b=a
  j=np.arange(H,dtype='f')*min(b,H)/H;i=np.arange(W,dtype='f')*min(a,W)/W
  A=rng.standard_normal((int(j[-1])+2,int(i[-1])+2),dtype='f')
  x=i.astype(int);y=j.astype(int);f=(i-x).astype('f');g=(j-y).astype('f')[:,None]
  f=f*f*(3-2*f);g=g*g*(3-2*g)
  a=A[:,x]*(1-f)+A[:,x+1]*f
  return a[y]*(1-g)+a[y+1]*g
 def noise(freq):return n(max(1.5,l*freq),max(1.5,b*freq))
 fine=rng.standard_normal((H,W),dtype='f')
 stain=noise(16)*.62+noise(48)*.35+noise(135)*.28+noise(520)*.16+fine*.11
 dirt=clip((stain-.61)*1.3)
 grain=n(3,H*.34)*.52+n(12,H*.8)*.49+n(1,H*.1)*.29
 edge=np.minimum(np.minimum(u,1-u)*l,np.minimum(v,1-v)*b)
 wear=clip(1-edge/.006+stain*.28)
 h=fine*.045+noise(420)*.08;rough=.79;metal=0;ao=1
 def col(c):return np.array(c,dtype='f')+u[...,None]*0
 typ=m[0] if type(m)==tuple else m
 if typ in ['elm','horse','top','mane','end']:
  x,y=u*l,v*b
  if typ=='top':x,y=v*b,u*l
  y=y+.0016*np.sin(42*x+11*y)+noise(20)*.0005
  grain=grain if typ!='top' else n(W*.32,4)
  ix=((x*.96+rng.random())*1536).astype(int)%1536;iy=((y*1.23+rng.random())*1536).astype(int)%1536
  g=(elm[iy,ix]-.455)*1.87
  rings=np.sin(1740*y+4*np.sin(228*y+45*x)+.48*grain)
  if typ=='end':rings=np.sin(530*np.hypot(x-.41*l,y-.46*b)+stain)
  splits=clip((-grain-1.12)*2.6)*clip(.62+noise(35))
  c=col([129,90,56] if typ in ['horse','top'] else [99,75,54])
  c+=((g*122+grain*15+rings*6-65*splits)+wear*25)[...,None]
  h+=grain*.103+.07*rings+.25*g-splits*.56
  if typ in ['horse','mane','top']:
   paint=clip((noise(42)*.48+noise(112)*.31+noise(435)*.29+fine*.17-.29-wear*.65)*5)
   tint=col([128,42,28] if typ!='mane' else [50,40,32])
   if typ=='mane':paint=.71+.29*paint
   if typ=='top':
    tint=mix(tint,[46,74,73],(u<.56).astype('f'))
    paint*=clip(np.sin(u*24)*3+.4)*.88
   c=mix(c,tint+(grain*8+g*56)[...,None],paint*.93);h+=paint*.31
 elif typ in ['pole','reed','cane','warp','weft','cut','mat']:
  c=col([161,125,76] if typ!='warp' else [118,87,54])
  if typ=='weft':c+=rng.uniform(-17,13)
  fleck=clip((grain+noise(180)*.36-1.35)*2.6)
  c+=(grain*18-64*fleck+12*noise(8)+wear*14)[...,None];h+=grain*.12-fleck*.31
  if typ=='pole':
   d=np.minimum.reduce([abs(u-t+noise(110)*.00039) for t in m[1]])*m[3]
   joint=np.exp(-d*3.4);lip=np.exp(-((d-.22)/.087)**2)
   c+=(-112*joint+lip*33-20*np.exp(-d*1.5))[...,None]
   c=mix(c,[63,40,23],clip((u-m[2])*350))
   h+=lip*.55-joint*.43;ao=1-.34*joint
  if typ in ['pole','cane','warp','weft','reed']:
   fox=clip((noise(48)+.52*noise(190)+.24*fine-1.22)*2.8)
   scratches=clip((grain+noise(38)*.28-1.18)*3)*clip(noise(34)+.28)
   c-=((fox*.41+scratches*.22)[...,None])*c;h-=fox*.26+scratches*.48
   c=mix(c,[178,156,115],clip(noise(6)*.19+.13))
  if typ=='mat':
   a=np.cos(tau*u*32);d=np.cos(tau*v*20);f=np.where(a*d>0,abs(a),abs(d))
   c+=(f*39-45)[...,None];h+=f
  if typ in ['weft','warp']:
   # longitudinal split reeds and raised borders
   f=np.abs(np.sin(tau*v*3))
   c+=(-26*(1-f)**5+12*f)[...,None];h+=.29*f
 elif typ in ['iron','coin','gilt']:
  f=noise(31)*.47+noise(121)*.42+noise(293)*.38+fine*.24
  rust=clip((f+.045)*2.2)
  c=mix(col([66,63,56]),[116,57,29],rust)
  if typ!='iron':c=mix(col([162,114,57]),[63,89,71],clip((f-.16)*2.4))
  c+=(fine*15+noise(232)*17+wear*14)[...,None]
  metal=clip((.22-rust)*6);rough=.69+.22*rust;h+=noise(346)*.2+fine*.13-rust*.4

 elif typ.startswith('plume'):
  c=col([[155,60,38],[61,99,91],[202,152,78],[56,73,92],[172,91,71],[219,195,142]][int(typ[-1])])
  q=abs(v-.5)*2;line=u-.135*q+.034*q*q+.005*stain
  barb=np.sin(line*540)+.58*np.sin(line*960)
  c=mix(c,[227,206,159],clip((.44-u)*1.9+np.exp(-q*41)*.94))
  c=mix(c,[50,42,35],clip((np.sin(32*line+1.5*stain)-.36)*.82)*(.16+.6*u))
  c+=(barb*24-28*q+grain*7)[...,None];h+=barb*.27;rough=.72
 elif typ in ['stone','jade','chalk']:
  c=col({'stone':[97,88,81],'jade':[100,114,102],'chalk':[181,161,132]}[typ])
  c+=(noise(80)*15+fine*9+clip((.08-abs(v-u*.43-.36+stain*.05))*20)*28)[...,None]
  rough=.63
 else:
  c=col(dict(indigo=[61,86,100],madder=[156,71,54],sage=[112,122,91],quilt=[69,100,110],hem=[166,82,56],twine=[156,120,78],red=[140,53,35],linen=[179,148,111],sash=[143,55,39],ink=[44,30,20],quill=[206,177,128],tail=[177,98,43],tiger=[193,114,47])[typ])
  if typ in ['quilt','indigo','madder','sage']:
   x=u*(14 if typ=='quilt' else 4.3);y=v*(7.5 if typ=='quilt' else 9.5)
   x+=.06*noise(23);y+=.05*noise(26)
   xx=x+.5*(np.floor(y)%2);a=xx%1-.5;b1=y%1-.5
   angle=np.arctan2(b1,a)+np.floor(xx)*2.37+np.floor(y)
   r=np.hypot(a,b1)
   petals=clip((.19+.063*np.cos(angle*5)-r)*48)
   leaf=np.hypot((r-.327)*1.1,np.sin(angle-1.4-.7*r)*.23)
   c=mix(c,[171,166,113],clip((.088-leaf)*66)*.83)
   c=mix(c,[214,188,146],clip((.057-np.hypot(a-.295,b1+.255))*44))
   c=mix(c,mix(col([225,203,166]),[194,115,84],((np.floor(xx)+np.floor(y))%3==0).astype('f')),petals)
   c=mix(c,[168,105,55],clip((.055-r)*46))
   if typ=='quilt':
    e=np.minimum(np.minimum(u,1-u)*2,np.minimum(v,1-v))
    c=mix(c,[164,79,54],clip((.052-e)*450))
    c=mix(c,[216,181,133],clip((.004-abs(e-.039))*620))
    seam=np.minimum(abs((u*6+v*3)%1-.5),abs((u*6-v*3)%1-.5))
    furrow=np.exp(-seam*38)
    h-=.48*furrow;c*=(1-.22*furrow)[...,None]
    c=mix(c,[206,174,133],(seam<.009)*(np.sin(456*u)>.1)*.75)
   c=mix(c,[163,138,110],clip(.14+.14*stain+.21*wear))
   c-=((.23*clip((noise(31)+noise(113)*.37-1.15)*1.7)+.14*wear)[...,None])*c
  if typ in ['tiger','tail']:
   stripe=np.sin(v*tau*8+u*7+stain*.34) if typ=='tiger' else np.sin(u*28)
   c=mix(c,[54,42,32],clip((stripe-.48-abs(u-.54)*.94)*5))
   if typ=='tiger':c=mix(c,[214,183,131],clip((.28-u)*6))
  if typ=='twine':
   thread=np.cos(tau*(u*max(6,l*210)+v*3))
   c+=(thread*26+grain*14)[...,None];h+=thread*.5
  if typ in ['sash','red','hem']:
   stitch=(np.sin(u*tau*max(6,l*165))>-.26)*clip((.028-abs(v-.14))*70)
   c=mix(c,[210,167,113],stitch*.74)
  weave=np.cos(u*W*2.48)*np.sin(v*H*2.89)
  c+=(weave*16+fine*12)[...,None];h+=weave*.22
  rough=.9
 c=c*(.975+.133*stain-.435*dirt-.29*clip((noise(218)+fine*.5-1.6)*1.4))[...,None]
 h-=dirt*.23
 dy,dx=np.gradient(h);nm=np.stack([-dx*1.65,-dy*1.65,np.ones_like(h)],axis=2)
 nm=.5+.5*nm/np.linalg.norm(nm,axis=2,keepdims=True)
 orm=np.stack([clip(ao-.14*dirt+np.minimum(h,0)*.22),clip(rough+.056*stain+.027*fine-.06*wear),metal+u*0],axis=2)
 return clip(c/255),nm,orm
def bake(name,charts,boxes,path):
 mats=[np.empty((2048,2048,4),'f') for i in range(3)]
 for a,c in zip(mats,[(.42,.31,.21,1),(.5,.5,1,1),(1,.8,0,1)]):a[:]=c
 for i,(l,b,m) in enumerate(charts):
  x,y,w,h=boxes[i]
  for a,t in zip(mats,tex(m,w,h,l,b,124+i)):
   a[y-6:y+h+6,x-6:x+w+6,:3]=np.pad(t,((6,6),(6,6),(0,0)),mode='edge')
 ims=[]
 for i,(a,suf) in enumerate(zip(mats,['BaseColor','Normal','ORM'])):
  im=bpy.data.images.new(name+'_'+suf,2048,2048,alpha=False)
  im.colorspace_settings.name='Non-Color' if i else 'sRGB'
  im.pixels.foreach_set(a.ravel());im.update()
  im.filepath_raw=path+im.name+'.png';im.file_format='PNG';im.save();ims.append(im)
 return ims

