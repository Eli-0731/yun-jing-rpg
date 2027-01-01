import struct,numpy as np,collections
from PIL import Image,ImageDraw,ImageFont
C='D:/chengtian/1-進行中/unity63-main/apps/game/Captures/A12/'
b=open(C+'reach.bin','rb').read(); nx,nz=struct.unpack_from('<ii',b,0); x0,z0,s=struct.unpack_from('<fff',b,8); n=struct.unpack_from('<i',b,20)[0]
a=np.frombuffer(b,dtype=np.dtype([('i','<i4'),('j','<i4'),('y','<f4'),('c','<i4'),('ok','<i4')]),count=n,offset=24)
im=Image.open(C+'reach_top.png').convert('RGB'); W,H=im.size; px=W/(nx*s)
A=np.asarray(im).astype(float)*.62; ov=np.zeros((nx,nz,4))
m=a['c']==0; ov[a['i'][m],a['j'][m]]=(40,220,90,.38); t=m&(a['ok']==0); ov[a['i'][t],a['j'][t]]=(255,0,255,1)
cnt=collections.Counter(a['c'][~m].tolist()); big=[]
for c,k in cnt.most_common():
    q=a[a['c']==c]; 
    if k*s*s<2: break
    ov[q['i'],q['j']]=(255,60,40,.85); big.append((k*s*s,x0+(q['i'].mean()+.5)*s,z0+(q['j'].mean()+.5)*s,q['y'].mean(),x0+q['i'].min()*s,x0+q['i'].max()*s,z0+q['j'].min()*s,z0+q['j'].max()*s))
o=np.flipud(ov.transpose(1,0,2)); o=np.asarray([np.asarray(Image.fromarray(o[...,k].astype('f4')).resize((W,H),0)) for k in range(4)]).transpose(1,2,0)
R=A*(1-o[...,3:])+o[...,:3]*o[...,3:]; R=Image.fromarray(R.clip(0,255).astype('uint8')); d=ImageDraw.Draw(R); f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',26)
P=lambda x,z:((x-x0)*px,H-(z-z0)*px)
for k,g in enumerate(big): d.text(P(g[1],g[2]),str(k+1),font=f,fill='yellow',stroke_width=3,stroke_fill='black')
for x in range(-100,100,20): d.text((P(x,0)[0],4),str(x),font=f,fill='white')
for z in range(-160,46,20): d.text((4,P(0,z)[1]-14),str(z),font=f,fill='white')
R.save(C+'reach_map.jpg',quality=90)
print('not reachable pockets >=2 m2:',len(big)); [print(k+1,'%.0f m2 at x%.1f z%.1f y%.1f  x %.0f..%.0f z %.0f..%.0f'%g) for k,g in enumerate(big)]
q=a[t]; print('trapped cells',t.sum()); 
if t.sum():
    from collections import defaultdict
    d2=defaultdict(list); [d2[(int((x0+i*s)//4),int((z0+j*s)//4))].append(y) for i,j,y in zip(q['i'],q['j'],q['y'])]; print([(k[0]*4+2,k[1]*4+2,len(v),round(min(v),1)) for k,v in d2.items()])
L=[l.rstrip('\n').split('\t') for l in open(C+'reach.txt',encoding='utf-8')]; print([ (l[1],l[2]) for l in L if l[0]=='B'][:70])
