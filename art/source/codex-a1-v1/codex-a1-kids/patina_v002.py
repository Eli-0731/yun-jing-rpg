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
 if typ in ('flank','carving'):
  x=u*.33-.68;y=v*.24-.12
  a=x+.22*y;d=y-.22*x+.0019*np.sin(38*x+6*y)+.00048*noise(28)
  ix=((a*1.39+2.74)*1536).astype(int)%1536;iy=((d*1.71+.31)*1536).astype(int)%1536
  g=(elm[iy,ix]-.455)*1.72
  streak=n(6,H*.67)
  scrape=np.sin(1930*d+np.sin(378*d+39*a)*2.8+.67*grain)
  c=col([113,75,43])+(g*98+grain*7+scrape*5+noise(25)*7)[...,None]
  h=.11*grain+.052*fine+.074*scrape+.22*g
  # Shallow gouge cuts taper at both ends. Pigment collects inside these cuts.
  cut=u*0;lip=u*0;recess=u*0
  if typ=='carving':
   for ox,oy,angle,count in [(-.607,-.023,1.06,17),(-.58,.039,1.19,10),(-.639,-.088,.64,7),(-.467,.016,.26,17),(-.512,.051,.14,7),(-.568,.079,1.94,4)]:
    for _ in range(count):
     cx=ox+rng.uniform(-.031,.031);cy=oy+rng.uniform(-.027,.027)
     A=angle+rng.normal()*.17;sn,cs=np.sin(A),np.cos(A)
     length=rng.uniform(.006,.025);width=rng.uniform(.00085,.0038)
     jj=slice(max(0,int((cy+.09)*H/.24)),max(0,int((cy+.15)*H/.24)))
     ii=slice(max(0,int((cx+.65)*W/.33)),max(0,int((cx+.71)*W/.33)))
     xx=x[jj,ii]-cx;yy=y[jj,ii]-cy
     along=(xx*cs+yy*sn)/length
     q=along**2+((yy*cs-xx*sn)/width+.4*along**2)**2
     cut[jj,ii]=np.maximum(cut[jj,ii],clip(1-q)**.76)
     lip[jj,ii]=np.maximum(lip[jj,ii],clip(1-abs(q-1)*3)*.9)
   for cx,cy,rx,ry in [(-.58,.011,.014,.013),(-.654,-.075,.007,.006),(-.577,.088,.005,.013),(-.605,.069,.004,.01)]:
    dist=np.hypot((x-cx)/rx,(y-cy)/ry)
    recess+=np.exp(-((dist-.94)*4.9)**2)
   for ax,ay,bx,by in [(-.657,-.094,-.634,-.084),(-.537,.065,-.517,-.033),(-.543,.064,-.565,.078),(-.65,-.042,-.596,-.09)]:
    s=clip(((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2))
    recess+=np.exp(-np.square(np.hypot(x-ax-s*(bx-ax),y-ay-s*(by-ay))/.0055))
  else:
   recess=clip(1-abs(v-.48)*5)*clip(.65+.5*noise(21))
   c+=((abs(v-.5)*39)-6)[...,None]
  paint=clip((cut*.70+recess+.134*noise(130)+.084*fine-.56)*3.4)
  c=mix(c,[76,20,13],paint*.86)
  c+=(lip*14-cut*9)[...,None];h+=.28*lip-1.29*cut-.54*recess;rough=.68
  dirt*=.46
 elif typ in ['elm','horse','top','mane','end']:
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
 elif typ in ('rust_ring','rust_hook'):
  patches=clip((noise(32)*.52+noise(135)*.32+fine*.14-.56)*1.85)
  pits=clip((noise(320)+fine*.38-1.14)*2.1)
  c=col([69,45,32])+(noise(30)*5+noise(208)*5+fine*5-pits*13)[...,None]
  c=mix(c,[145,68,29],patches*.72)
  if typ=='rust_ring':
   rub=np.maximum(np.exp(-((u-.652)/.012)**2),np.exp(-((u-.856)/.014)**2))
   rub=rub*(.46+.54*np.cos((v-.50)*tau))
  else:
   rub=np.maximum(np.exp(-((u-.277)/.025)**2),np.exp(-((u-.657)/.029)**2))
   rub=rub*(.62+.38*np.cos(v*tau))+.78*clip((u-.855)*23)*clip((.992-u)*27)*(.5+.5*np.cos((v-.25)*tau))
  polished=clip((rub-.24+grain*.082+fine*.033)*2.65)
  metal=polished;rough=.78-.49*polished+.057*pits
  c=mix(c,col([176,163,145])+(grain*11)[...,None],polished)
  h=(.09*fine+.13*noise(415)-.42*pits)*(1-.8*polished);dirt*=.22;stain*=.4;wear*=0
 elif typ in ['iron','coin','gilt']:
  f=noise(31)*.47+noise(121)*.42+noise(293)*.38+fine*.24
  rust=clip((f+.045)*2.2)
  c=mix(col([66,63,56]),[116,57,29],rust)
  if typ!='iron':c=mix(col([162,114,57]),[63,89,71],clip((f-.16)*2.4))
  c+=(fine*15+noise(232)*17+wear*14)[...,None]
  metal=clip((.22-rust)*6);rough=.69+.22*rust;h+=noise(346)*.2+fine*.13-rust*.4

 elif typ.startswith('plume'):
  c=col([90,62,39])
 elif typ=='pebble':
  idx=m[1]
  colors=[[76,74,70],[127,113,96],[91,81,70],[66,63,59],[144,136,123],[84,84,82],[76,70,65],[156,151,138],[85,83,82],[115,92,73],[54,55,54],[155,146,128],[102,99,92],[64,65,67]]
  freckles=clip((noise(660)+fine*.61-1.39)*2.5)
  silica=clip((-noise(870)+fine*.55-1.34)*2.3)
  c=col(colors[idx])+(noise(81)*6+noise(290)*4+fine*3-40*freckles+47*silica)[...,None]
  if idx in [6,13] and b>.043:
   vein=np.exp(-((u-.43-.21*np.sin(6.28*v+.57*idx)+.018*noise(140)+.003*fine)/.016)**2)
   c=mix(c,[177,169,146],vein*.36)
  h=.019*fine+.032*noise(220)-.05*freckles;rough=.47+.047*noise(51);dirt*=.17;stain*=.26;wear*=0
 elif typ in ('hemp','sand','sewn'):
  if typ=='sand':
   c=col([150,111,67])+rng.uniform(-57,50);h=fine*.12
  elif typ=='hemp':
   rope=np.sin(tau*(v*3.0-u*2.4+.086*stain))
   c=col([99,70,41])+(rope*24+grain*17+fine*9+rng.uniform(-18,16)+24*u**3)[...,None]
   h+=rope*.56+.15*grain;rough=.94
  else:
   stitch=clip((np.sin(tau*u*19+.20*stain)+.03)*3)
   c=mix(col([100,78,57]),[167,132,89],stitch*.79)
   h+=.32*stitch+.14*np.sin(tau*(u*31+v*2))
 else:
  c=col(dict(indigo=[61,86,100],madder=[156,71,54],sage=[112,122,91],quilt=[69,100,110],hem=[166,82,56],twine=[156,120,78],red=[140,53,35],linen=[179,148,111],sash=[143,55,39],ink=[44,30,20],quill=[206,177,128],tail=[177,98,43],tiger=[193,114,47])[typ])
  if typ in ['quilt','indigo','madder','sage']:
   blanket=typ=='quilt'
   c=col(dict(indigo=[62,75,82],madder=[117,76,67],sage=[86,92,73],quilt=[69,87,92])[typ])
   # Tiny staggered sprigs with softened dye boundaries, abraded in patches.
   x=u*(27 if blanket else 7.5)+.07*noise(25)+.015*noise(131)
   y=v*(14 if blanket else 15.0)+.06*noise(27)+.018*noise(118)
   cell=np.floor(y);xx=x+.5*(cell%2);ix=np.floor(xx)
   angle=ix*2.319+cell*1.76
   xx=xx%1-.51+.07*np.sin(angle*4);yy=y%1-.49+.056*np.cos(angle)
   a=xx*np.cos(angle)+yy*np.sin(angle);d=yy*np.cos(angle)-xx*np.sin(angle)
   fade=clip(.63-.19*noise(40)-.15*noise(218)-.085*fine-.19*wear)
   r=np.hypot(a,d-.075)
   petals=clip((.18+.042*np.cos(np.arctan2(d-.075,a)*5)-r)*8.9)
   bud=clip((.118-np.hypot(a-.221,d+.182))*11)
   leaves=clip((.106-np.hypot((a+.106)*.69,d+.171+.46*a))*11)
   stem=clip((.041-abs(a-.058*np.sin(9*d)))*19)*clip((-d)*40)*clip((d+.37)*28)
   c=mix(c,[136,128,91],fade*np.maximum(leaves,stem))
   c=mix(c,mix(col([165,144,111]),[145,89,70],(np.sin(angle*2)>.18).astype('f')),fade*np.maximum(petals,bud))
   c=mix(c,[96,71,52],fade*clip((.082-r)*14))
   if blanket:
    e=np.minimum(np.minimum(u,1-u)*2,np.minimum(v,1-v))
    c=mix(c,[112,69,56],clip((.048-e)*330)*.88)
    c=mix(c,[159,133,98],clip((.0038-abs(e-.037))*520)*.79)
    seam=np.minimum(abs((u*6+v*3)%1-.5),abs((u*6-v*3)%1-.5))
    furrow=np.exp(-seam*38)
    h-=.48*furrow;c*=(1-.22*furrow)[...,None]
    c=mix(c,[178,149,112],(seam<.009)*(np.sin(456*u)>.1)*.7)
   else:
    band=np.minimum(v,abs(v-.5))
    band=np.minimum(band,1-v)
    stitch=clip((.0034-abs(band-.017))*480)*clip((np.sin(u*tau*17)+.17)*6)
    c=mix(c,[177,147,102],stitch*.63);h+=.56*stitch-.38*np.exp(-120*band)
   nap=clip((n(W*.42,H*.17)+.47*fine-1.16)*1.4)
   tide=noise(19)+noise(72)*.27+.13*noise(218)
   c=mix(c,[151,134,106],clip(.13+.106*stain+.23*wear+.22*nap))
   c=mix(c,[67,47,27],(.35*clip((tide-.65)*1.46)+.09*np.exp(-((tide-.73)*6)**2)))
   h+=.17*nap;dirt*=.47;stain*=.55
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
 dust=.045 if typ in ('carving','flank','pebble','rust_ring','rust_hook') else .29
 c=c*(.975+.133*stain-.435*dirt-dust*clip((noise(218)+fine*.5-1.6)*1.4))[...,None]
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
