# 在「走得到」的地圖上找路，產生走遍小巷、院子、水邊的路線檔 lanes.txt
import struct,sys,numpy as np,heapq
from scipy.ndimage import distance_transform_edt
C='D:/chengtian/1-進行中/unity63-main/apps/game/Captures/A12/'
b=open(C+'reach.bin','rb').read(); nx,nz=struct.unpack_from('<ii',b,0); x0,z0,s=struct.unpack_from('<fff',b,8); n=struct.unpack_from('<i',b,20)[0]
a=np.frombuffer(b,dtype=np.dtype([('i','<i4'),('j','<i4'),('y','<f4'),('c','<i4'),('ok','<i4')]),count=n,offset=24); a=a[(a['c']==0)&(a['ok']==1)]
Y=np.full((nx,nz),np.nan)
for i,j,y in zip(a['i'],a['j'],a['y']):
    if np.isnan(Y[i,j]) or y>Y[i,j]: Y[i,j]=y
w=open(C+'water.bin','rb').read(); wn=struct.unpack_from('<ii',w,0); wa=np.frombuffer(w,'<f4',offset=20).reshape(*wn,2); wx0,wz0,ws=struct.unpack_from('<fff',w,8)
def wl(x,z): i,j=round((x-wx0)/ws),round((z-wz0)/ws); return wa[i,j,0] if wa[i,j,1]>-90 else -99
free=~np.isnan(Y); clr=distance_transform_edt(free)*s
D=np.zeros((nx,nz)); 
for i in range(nx):
    for j in range(nz):
        if free[i,j]: D[i,j]=max(0,wl(x0+(i+.5)*s,z0+(j+.5)*s)-Y[i,j])
ok=free&(D<.45)&(clr>.42); cell=lambda x,z:(int((x-x0)/s),int((z-z0)/s)); pos=lambda c:(x0+(c[0]+.5)*s,z0+(c[1]+.5)*s)
def snap(x,z):
    i,j=cell(x,z); best=None
    for r in range(0,14):
        for u in range(-r,r+1):
            for v in range(-r,r+1):
                if max(abs(u),abs(v))!=r: continue
                p,q=i+u,j+v
                if 0<=p<nx and 0<=q<nz and ok[p,q] and clr[p,q]>.5: return (p,q)
    return None
def path(A,B):
    g={A:0}; pr={}; h=[(0,A)]
    while h:
        f,c=heapq.heappop(h)
        if c==B: break
        for u in(-1,0,1):
            for v in(-1,0,1):
                if u==v==0: continue
                q=(c[0]+u,c[1]+v)
                if not(0<=q[0]<nx and 0<=q[1]<nz) or not ok[q] or abs(Y[q]-Y[c])>.36: continue
                k=clr[q]; w=g[c]+np.hypot(u,v)*(1+(3 if k<.55 else 1.2 if k<.9 else .3 if k<1.4 else 0)+D[q]*3)
                if w<g.get(q,1e18): g[q]=w; pr[q]=c; heapq.heappush(h,(w+np.hypot(q[0]-B[0],q[1]-B[1]),q))
    if B not in pr and A!=B: return None
    o=[B]
    while o[-1]!=A: o.append(pr[o[-1]])
    return o[::-1]
def simp(P,e=.45):
    if len(P)<3: return P
    a,b=np.array(P[0]),np.array(P[-1]); d=b-a; L=np.hypot(*d); q=np.array(P)-a; t=np.abs(q[:,0]*d[1]-q[:,1]*d[0])/max(L,1e-6) if L>0 else np.hypot(*q.T); k=int(t.argmax())
    return [P[0],P[-1]] if t[k]*s<e else simp(P[:k+1],e)[:-1]+simp(P[k:],e)
STOPS=[('start',-13,-20),('w1_house',-34,-13),('bridge_w',-56,-19),('nw_yard',-68,7),('nw_front',-57,8),('w_house',-66,-22),('w_yard',-66,-33.5),('w_garden',-54,-40),('w_back',-52,-20),('bridge_e',-38,-15.5),('sw_back',-33,-28),('sw_mid',-20,-37),('yard39',-13,-37),('field_w',-22,-50),('field_s',-20,-64),('pen',-14,-74),('shed',-28,-84),('yard13',-13,-92),('lane_s',1,-80),('yard4',14,-89),('field_se',10,-97),('dry',22,-82),('lane_e1',24,-76),('lane_e2',33,-62),('yard14',20,-66),('yard7',20,-56),('yard17',12,-54),('yard28',11,-70),('mid_e',0,-62),('p25',-3,-40),('big1',5,-32),('gap_e',21,-28),('lane_e3',30,-42),('yard2',48,-51),('yard19',50,-62),('e_road',64,-70),('far_e',70,-40),('e_shed',55,-36),('n22',72,-14),('thresh',50,0),('thresh2',38,-5),('yard18',40,22),('ne',28,30),('n5',20,12),('n24',12,26),('n35',8,36),('n16',-12,30),('n6',-30,20),('west_t',-30,0),('plaza',-8,-12)]
if len(sys.argv)>1: k=[n for n,_,_ in STOPS].index(sys.argv[1]); STOPS=STOPS[k:]
out=[]; miss=[]; cur=None; names=[]
for nm,x,z in STOPS:
    c=snap(x,z)
    if c is None: miss.append(nm); continue
    if cur is None: cur=c; X=pos(c); out.append(f'{nm} {X[0]:.2f} {X[1]:.2f} 0 {Y[c]+2.2:.2f}'); continue
    P=path(cur,c)
    if P is None: miss.append(nm+'(no path)'); continue
    pts=simp(P)[1:]
    for k,p in enumerate(pts): X=pos(p); out.append(f"{nm if k==len(pts)-1 else nm+'.'+str(k)} {X[0]:.2f} {X[1]:.2f} 0 0")
    cur=c
open('D:/chengtian/4-素材與快取/a2-plan/unity/lanes.txt','w').write('\n'.join(out)); L=0; q=[tuple(map(float,o.split()[1:3])) for o in out]; L=sum(np.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(q,q[1:])); print('points',len(out),'length %.0f m'%L,'missing',miss)
