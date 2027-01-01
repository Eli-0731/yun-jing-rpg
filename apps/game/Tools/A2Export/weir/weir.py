# 青溪石壩 v8（12/26）：亂石疊砌＋水閘；水流由石頭高低算出來。輸出 out/*.bin（Unity 座標）＋ zones/ZN03_Weir_v008.blend
#   python bl.py <log> -b --factory-startup -P weir.py
import bpy, bmesh, math, random, struct, sys, time, numpy as np
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
O='D:/chengtian/4-素材與快取/a2-plan/weir/out/'; T0=time.time()
WM=Matrix.Translation((-37.5,-62,0))@Matrix.Rotation(math.radians(-20),4,'Z'); UP,DN=-.85,-1.35
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
R=random.Random(826); S=[]     # 每塊石頭：頂點、面、P 座標、kind、顏色
def grid_cube(nx,ny,nz):
    V={};F=[]
    def v(i,j,k):
        q=(i,j,k)
        if q not in V: V[q]=len(V)
        return V[q]
    def face(a,b,fn):
        for i in range(a):
            for j in range(b): F.append((fn(i,j),fn(i+1,j),fn(i+1,j+1),fn(i,j+1)))
    face(nx,ny,lambda i,j:v(i,ny-j,0)); face(nx,ny,lambda i,j:v(i,j,nz)); face(nx,nz,lambda i,j:v(i,0,j)); face(nx,nz,lambda i,j:v(nx-i,ny,j)); face(ny,nz,lambda i,j:v(0,ny-i,j)); face(ny,nz,lambda i,j:v(nx,i,j))
    P=np.array([(2*i/nx-1,2*j/ny-1,2*k/nz-1) for i,j,k in V],'f'); return P,np.array(F,'i')
CACHE={}
def stone(c,w,d,h,rz=0,rx=0,ry=0,e=3.6,moss=.10,tone=None,rough=1.,cell=.045,cuts=5,top=None):
    n=[max(4,min(18,round(q/cell))) for q in(w,d,h)]; key=tuple(n)
    if key not in CACHE: CACHE[key]=grid_cube(*n)
    P,F=CACHE[key]; Q=P*np.array((1,1,1),'f'); Q=np.sign(Q)*np.abs(np.sin(Q*math.pi/2))**1.0 if False else Q
    r=(np.abs(Q)**e).sum(1)**(1/e); Q=Q/r[:,None]*1.06; Q=Q*np.array((w,d,h))/2; sd=Vector((R.uniform(-90,90),R.uniform(-90,90),R.uniform(-90,90))); m=min(w,d,h)
    for _ in range(cuts):      # 敲過的平面
        nn=np.array((R.gauss(0,1),R.gauss(-.25,1),R.gauss(.25,.8))); nn/=np.linalg.norm(nn); s=(Q@nn).max(); lim=s-R.uniform(.05,.22)*m; q=Q@nn-lim; Q=Q-np.outer(np.clip(q,0,None)*.9,nn)
    a=np.empty(len(Q)); cr=np.empty(len(Q))
    for i,p in enumerate(Q):
        v=Vector(p); a[i]=.075*m*noise.fractal(v*(1.1/m)+sd,1,2,3)*1.4+.022*rough*noise.fractal(v*9+sd,1,2,4)-.018*rough*max(0,.12-abs(noise.noise(v*4.5+sd)))/.12*(noise.noise(v*2+sd*2)>.05)
        cr[i]=.007*rough*noise.fractal(v*34+sd,1,2,2)
    nr=Q/np.maximum(np.linalg.norm(Q/np.array((w,d,h)),axis=1),1e-6)[:,None]/np.array((w,d,h))**2; nr/=np.maximum(np.linalg.norm(nr,axis=1),1e-6)[:,None]; Q=Q+nr*(a+cr)[:,None]
    M=np.array(Euler((rx,ry,rz)).to_matrix()); L=Q@M.T
    if top is not None: c=(c[0],c[1],top-L[:,2].max())
    L=L+np.array(c); g=R.choice((0,0,1)) ; t=R.uniform(.66,1.18) if tone is None else tone; hi=np.array((.262,.226,.176) if not g else (.225,.215,.19))*t*np.array((R.uniform(.95,1.06),1,R.uniform(.92,1.06)))
    S.append(dict(L=L,F=F,P=Q+np.array(sd)*.31,k=2+min(max(moss+R.uniform(-.04,.05),.01),.2)*4*.98,hi=hi)); return L
def smooth(a,b,x): t=min(max((x-a)/(b-a),0),1); return t*t*(3-2*t)
crest_y=lambda x:.10*math.sin(x*.55+.6)+.05*math.sin(x*1.7)      # 壩不是一直線
def course(x0,x1,z0,z1,yc,depth,wr=(.30,.62),jit=.03,moss=.08,topfn=None,dj=.06,e=3.4):
    x=x0
    while x<x1-.12:
        w=min(R.uniform(*wr),x1-x+.05); cx=x+w/2; h=(z1-z0)*R.uniform(.98,1.10); d=depth*R.uniform(.9,1.1)
        stone((cx,yc+crest_y(cx)+R.gauss(0,jit),(z0+z1)/2+R.gauss(0,.010)),w*1.05,d,h,R.gauss(0,.06),R.gauss(0,.05),R.gauss(0,.045),e=R.uniform(e-.6,e+.8),moss=moss,top=topfn(cx) if topfn else None); x+=w
# —— 壩身：水面下大石、三層亂石、壩頂大石 ——
X0,XW,XD,XP=-6.6,2.45,3.95,5.0      # 西岸、出水段終點、乾段終點、水閘墩
course(X0,XP,-2.05,-1.60,-.20,.80,(.5,.9),moss=.02)
course(X0,XP,-1.63,-1.36,-.14,.72,(.36,.72),moss=.06)
course(X0,XP,-1.38,-1.13,-.07,.62,(.28,.58),moss=.12)
heads=[(-2.35,.21,-.785),(.10,.27,-.745),(1.62,.17,-.80)]      # 冒出水面的壩頂石（水從兩邊繞）
def ctop(x):
    for hx,hw,hz in heads:
        if abs(x-hx)<hw: return hz+R.gauss(0,.01)
    return -.915+R.uniform(-.022,.022) if x<XW else -.80+R.gauss(0,.02)
x=X0
while x<XD+.2:
    hh=next((q for q in heads if x-.05<=q[0]-q[1]*.6<x+.42),None); w=(hh[1]*2*R.uniform(.9,1.1) if hh and abs(x-(hh[0]-hh[1]))<.25 else R.uniform(.34,.70)); cx=x+w/2
    stone((cx,.06+crest_y(cx)+R.gauss(0,.03),0),w*1.05,R.uniform(.78,1.0),R.uniform(.27,.33),R.gauss(0,.05),R.gauss(0,.03),R.gauss(0,.03),e=R.uniform(3.2,4.6),moss=.15 if x<XW else .19,top=ctop(cx),cell=.042); x+=w
for x in np.arange(X0,XP,.62): stone((x+.3,.52+crest_y(x),-1.35),.72,.55,.8,R.gauss(0,.1),moss=.05,cell=.07,cuts=3)      # 上游側背石
for x in np.arange(X0,XP,.7): stone((x+.35,.12+crest_y(x),-1.5),.8,.5,.75,0,moss=.0,tone=.25,cell=.12,cuts=0)      # 壩心（不透光）
course(XW+.15,XD+.1,-.86,-.62,.02,.66,(.32,.62),moss=.19,topfn=lambda x:-.60+R.gauss(0,.03))      # 乾段多疊一層
course(XW+.55,XD+.1,-.62,-.46,.12,.50,(.3,.5),moss=.19,topfn=lambda x:-.43+R.gauss(0,.03))
# —— 壩腳亂石 ——
PT=[]
for _ in range(900):
    x=R.uniform(-5.6,4.6); y=-.75-abs(R.gauss(0,.75)); s=R.choice((.22,.3,.36,.45,.6))*R.uniform(.85,1.2)
    if any((x-a)**2+(y-b)**2<((s+q)*.46)**2 for a,b,q in PT) or len(PT)>58: continue
    PT.append((x,y,s)); near=y>-1.35; tz=(-1.27+R.uniform(-.10,.10) if near and R.random()<.42 else -1.46+R.uniform(-.16,.05)); stone((x,y,tz-s*.35),s*R.uniform(1.0,1.35),s,s*R.uniform(.62,.85),R.uniform(0,6.28),R.gauss(0,.12),R.gauss(0,.12),e=2.7,moss=.12,top=tz)
# —— 水閘石墩（方石疊砌）——
def pier(x0,x1,y0,y1,zs,moss=.17):
    for i,(a,b) in enumerate(zip(zs,zs[1:])):
        cx,cy=(x0+x1)/2,(y0+y1)/2; W,D=x1-x0,y1-y0; H=b-a
        if i%2: L=[(cx,y0+D*.27,W,D*.54),(cx,y1-D*.23,W,D*.46)]
        else: k=R.uniform(.44,.56); L=[(x0+W*k/2,cy,W*k,D),(x1-W*(1-k)/2,cy,W*(1-k),D)]
        for px,py,w,d in L: stone((px+R.gauss(0,.012),py+R.gauss(0,.015),(a+b)/2),w*1.03,d*1.02,H*1.05,R.gauss(0,.02),R.gauss(0,.012),R.gauss(0,.012),e=8.5,moss=moss if b>-.9 else .05,cell=.045,cuts=6,rough=1.1)
pier(3.86,4.93,-.78,.58,[-2.05,-1.68,-1.34,-1.02,-.72,-.40,-.11,.15]); stone((4.40,-.10,.24),1.22,1.50,.19,.02,e=6,moss=.2,cuts=5,cell=.05)
pier(6.10,7.10,-.74,.60,[-1.95,-1.60,-1.26,-.94,-.62,-.30,-.03,.15]); stone((6.62,-.07,.23),1.16,1.44,.18,-.03,e=6,moss=.2,cuts=5,cell=.05)
stone((5.52,-.08,-1.12),1.30,.80,.36,0,e=5,moss=.10,top=-.925); stone((5.52,-.24,-1.5),1.32,.80,.46,0,e=5,moss=.05); stone((5.50,-.30,-1.86),1.4,.9,.4,0,e=5,moss=.02)
for x,y,s,t in ((5.15,-1.05,.42,-1.24),(5.95,-1.15,.5,-1.20),(5.55,-1.55,.36,-1.36),(6.35,-1.3,.6,-1.06),(4.75,-1.25,.45,-1.18)): stone((x,y,0),s*1.2,s,s*.75,R.uniform(0,6),e=2.8,moss=.14,top=t)
# 12/26 過溪捷徑：乾段走上石墩的兩階、閘門後面的石板（管水的人站的地方）
stone((3.26,.12,0),.58,.74,.34,.03,e=6,moss=.16,top=-.15,cuts=4); stone((3.66,.16,0),.46,.72,.34,-.04,e=6,moss=.16,top=.10,cuts=4); stone((3.60,.10,-.42),.6,.62,.5,0,e=6,moss=.1,cuts=3)
stone((5.50,.43,.395),1.86,.50,.135,.015,e=7,moss=.2,top=.455,cuts=4,rough=.8)
print('WEIR stones',len(S),'tris',sum(len(s['F'])*2 for s in S),f'{time.time()-T0:.0f}s',flush=True)
# —— 合成一個網格 ——
def merge(S):
    off=0;V=[];F=[];P=[];K=[];C=[]
    for s in S: V.append(s['L']);F.append(s['F']+off);P.append(s['P']);n=len(s['L']);K.append(np.full(n,s['k']));C.append(np.tile(s['hi'],(n,1)));off+=n
    return np.concatenate(V),np.concatenate(F),np.concatenate(P),np.concatenate(K),np.concatenate(C)
V,F,P,K,C=merge(S); TR=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])
def vnorm(V,T):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros_like(V); [np.add.at(N,T[:,i],n) for i in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
N=vnorm(V,TR); bvh=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(int(i) for i in f) for f in F])
def H(x,y,z0=.2):
    r=bvh.ray_cast(Vector((x,y,z0)),Vector((0,0,-1))); return r[0].z if r[0] else -9.
# —— 水流：每 2.5 公分一條，從壩頂算拋物線；碰到石頭就貼著石頭往下滑 ——
def flow(xs,qfn,v0=.75):
    ys=np.arange(.75,-1.4,-.03); Hm=np.array([[H(x,y) for y in ys] for x in xs]); cr=np.array([Hm[i][(ys<.42)&(ys>-.36)].max() for i in range(len(xs))])      # 壩頂最高處
    dep=UP+.004-cr; q=np.clip(dep/.055,0,1); q=np.array([qi*qfn(x) for qi,x in zip(q,xs)]); g=np.exp(-.5*(np.arange(-6,7)/2.0)**2); g/=g.sum(); q=np.convolve(np.pad(q,6,'edge'),g,'valid')
    rows=[]
    for i,x in enumerate(xs):
        lip=next((k for k,y in enumerate(ys) if y<-.12 and Hm[i][k]<UP-.16),len(ys)-1); yl=ys[lip]+.03; pts=[]
        for y in np.linspace(.70,yl,14):
            f=smooth(.45,yl,y); pts.append((y,UP+.006-.030*f*f,0.,0.))
        z=pts[-1][1]; y=yl; vy=v0*(.8+.35*noise.noise(Vector((x*1.3,4,0)))); vz=.25; t=0; wh=0; dt=.012
        for s in range(90):
            t+=dt; vz+=9.8*dt; y-=vy*dt; z-=vz*dt; h=np.interp(-y,-ys,Hm[i])
            if z<h+.014 and h<UP-.02: z=h+.014; vz=max(.35,vz*.35); wh=min(1,wh+.10)
            pts.append((y,z,t,wh))
            if z<=DN+.004: break
        rows.append(pts)
    m=26; out=[]
    for p in rows:      # 沿弧長重取樣：壩頂 9 點、落下 17 點
        p=np.array(p); a=p[:14]; b=p[13:]; f=lambda A,n:np.stack([np.interp(np.linspace(0,1,n),np.r_[0,np.cumsum(np.hypot(np.diff(A[:,0]),np.diff(A[:,1])))]/max(1e-6,np.hypot(np.diff(A[:,0]),np.diff(A[:,1])).sum()),A[:,c]) for c in range(4)],1)
        out.append(np.concatenate([f(a,9),f(b,18)[1:]]))
    out=np.array(out); g=np.exp(-.5*(np.arange(-5,6)/1.5)**2); g/=g.sum()
    for j in range(out.shape[1]):
        for c in range(4): out[:,j,c]=np.convolve(np.pad(out[:,j,c],5,'edge'),g,'valid')
    return q,out
def ramp(x,a,b): return smooth(a,b,x)
def qmain(x):
    n=.5+.5*noise.noise(Vector((x*.9,3.3,1)))*1.6+.25*noise.noise(Vector((x*3.1,1.3,7))); return max(.0,min(1,.50+.62*n))*ramp(x,-4.75,-4.25)*(1-ramp(x,XW-.35,XW+.15))
xs=np.arange(-6.3,XW+.2,.025); q1,W1=flow(xs,qmain); xg=np.arange(5.10,5.97,.025); q2,W2=flow(xg,lambda x:min(1,ramp(x,5.10,5.17)*(1-ramp(x,5.89,5.95))),.55)
print('WEIR flow q',np.round(q1[::14],2).tolist(),f'{time.time()-T0:.0f}s',flush=True)
def sheet(xs,q,W,dy=0,seed=0,qk=1.):
    n,m=W.shape[:2]; V=np.zeros((n,m,3)); V[:,:,0]=xs[:,None]; V[:,:,1]=W[:,:,0]; V[:,:,2]=W[:,:,1]
    for i in range(n):
        for j in range(m):
            f=j/(m-1); b=noise.noise(Vector((xs[i]*2.6+seed,j*.12,seed)))*.05+noise.noise(Vector((xs[i]*9+seed,j*.2,seed)))*.018; V[i,j,1]+=(b*smooth(9,18,j)-dy*smooth(7,12,j)); V[i,j,0]+=.02*noise.noise(Vector((xs[i]*4,j*.3,seed+9)))*smooth(9,14,j)
    T=[(i*m+j,(i+1)*m+j,(i+1)*m+j+1) for i in range(n-1) for j in range(m-1)]+[(i*m+j,(i+1)*m+j+1,i*m+j+1) for i in range(n-1) for j in range(m-1)]
    s=np.cumsum(np.r_[np.zeros((1,n)),np.hypot(np.diff(W[:,:,0],axis=1),np.diff(W[:,:,1],axis=1)).T],0).T; uv=np.stack([np.broadcast_to(xs[:,None]+seed*7.7,(n,m)),np.minimum(s,s[:,8:9])/.75+W[:,:,2]],2); uv1=np.stack([W[:,:,2],W[:,:,3]],2); edge=np.minimum(1,np.arange(m)/5.)[None,:]*np.ones((n,1)); col=np.stack([np.clip(q[:,None]*qk,0,1)*np.ones((1,m)),W[:,:,3],edge,np.ones((n,m))],2)
    return V.reshape(-1,3),np.array(T,'i'),uv.reshape(-1,2),uv1.reshape(-1,2),col.reshape(-1,4)
def cat(L):
    off=0;o=[[] for _ in range(5)]
    for v,t,a,b,c in L: o[0].append(v);o[1].append(t+off);o[2].append(a);o[3].append(b);o[4].append(c);off+=len(v)
    return [np.concatenate(q) for q in o]
SH=cat([sheet(xs,q1,W1),sheet(xs,q1,W1,.035,3.1,.75),sheet(xg,q2,W2,0,5.),sheet(xg,q2,W2,.03,8.,.8)])
# —— 白沫：落水帶＋往下游拖的白線（R＝濃度，G＝離落水多遠，B＝閘口）——
gx=np.arange(-7.4,8.6,.10); gy=np.arange(-.30,-9.2,-.10); land=np.interp(gx,xs,W1[:,-1,0],left=W1[0,-1,0],right=-.6); land=np.where((gx>5.0)&(gx<6.1),np.interp(gx,xg,W2[:,-1,0]),land); qx=np.interp(gx,xs,q1,left=0,right=0)+np.where((gx>4.9)&(gx<6.2),np.interp(gx,xg,q2,left=0,right=0),0)
def blur(a,s): k=max(1,int(3*s/.1)); g=np.exp(-.5*(np.arange(-k,k+1)*.1/s)**2); g/=g.sum(); return np.convolve(np.pad(a,k),g,'valid')
fr=np.zeros((len(gx),len(gy))); fd=np.zeros_like(fr)
for j,y in enumerate(gy):
    d=land-y; s=.10+.16*max(0,-y-.5); b=blur(qx,s); fr[:,j]=b*np.where(d<-.12,0,np.clip((d+.12)/.16,0,1)*np.exp(-np.maximum(d,0)/.55))+0; fd[:,j]=b*np.clip((d+.05)/.4,0,1)*np.exp(-np.maximum(d,0)/3.6)
edge=np.minimum(np.minimum(np.arange(len(gx)),np.arange(len(gx))[::-1])/8,1)[:,None]*np.minimum(np.arange(len(gy))[::-1]/14,1)[None,:]; nx,ny=len(gx),len(gy); fv=np.stack([np.broadcast_to(gx[:,None],(nx,ny)),np.broadcast_to(gy[None,:],(nx,ny)),np.full((nx,ny),DN+.012)],2).reshape(-1,3); ft=np.array([(i*ny+j,i*ny+j+1,(i+1)*ny+j+1) for i in range(nx-1) for j in range(ny-1)]+[(i*ny+j,(i+1)*ny+j+1,(i+1)*ny+j) for i in range(nx-1) for j in range(ny-1)],'i')[:,[0,2,1]]
fc=np.stack([np.clip(fr,0,1),np.clip(fd,0,1),edge,np.ones((nx,ny))],2).reshape(-1,4); kp=(fc[ft][:,:,:2].max(2).max(1)>.012); ft=ft[kp]; u,inv=np.unique(ft,return_inverse=True); FO=(fv[u],inv.reshape(-1,3).astype('i'),fv[u][:,:2],fv[u][:,:2]*0,fc[u])
# —— 水花：小水珠＋薄霧（每片四點，位置在著色器裡算）——
def splash():
    V=[];T=[];A=[];B=[];Cc=[]; allx=[(x,q,W1[i,-1,0]) for i,(x,q) in enumerate(zip(xs,q1)) if q>.25]+[(x,q,W2[i,-1,0]) for i,(x,q) in enumerate(zip(xg,q2)) if q>.25]
    for k in range(760):
        x,q,y=R.choice(allx); mist=k%6==0; b=len(V); vx,vy,vz=(R.gauss(0,.10),-R.uniform(.05,.30),R.uniform(.12,.34)) if mist else (R.gauss(0,.40),R.gauss(-.25,.38),R.uniform(.5,1.55)*(.6+.4*q)); sz=R.uniform(.09,.20) if mist else R.uniform(.0022,.0062); seed=R.random(); life=R.uniform(1.0,1.8) if mist else 2*vz/9.8+.06
        for cx,cy in((-1,-1),(1,-1),(1,1),(-1,1)): V.append((x+R.uniform(-.0,.0),y-R.uniform(0,.0),DN+.02)); A.append((cx,cy)); B.append((seed,life)); Cc.append((vx,vy,vz,sz*(1 if not mist else -1)))
        T+=[(b,b+1,b+2),(b,b+2,b+3)]
    return np.array(V),np.array(T,'i'),np.array(A,'f'),np.array(B,'f'),np.array(Cc,'f')
SP=splash()
# —— 木閘：柱、橫樑、拉起一半的閘板 ——
WD=[]
def board(c,s,rot=(0,0,0),grain=2,tone=1.,cell=.06,wear=.006):
    n=[max(1,min(26,round(q/cell))) for q in s]; P0,F0=grid_cube(*n); Q=P0*np.array(s)/2; b=.010; sd=Vector((R.uniform(-50,50),R.uniform(-50,50),R.uniform(-50,50)))
    r=np.array(s)/2-b; I=np.clip(Q,-r,r); D=Q-I; l=np.linalg.norm(D,axis=1); Q=np.where((l>1e-6)[:,None],I+D/np.maximum(l,1e-6)[:,None]*b,Q); f=np.ones(3)*7; f[grain]=.8
    for i,p in enumerate(Q): v=Vector(p*f)+sd; Q[i]=p*(1+0)+np.array([noise.noise(v),noise.noise(v+Vector((9,0,0))),0 if grain==2 else noise.noise(v+Vector((0,9,0)))])*wear
    M=np.array(Euler(rot).to_matrix()); ax={2:[2,0,1],0:[0,2,1],1:[1,2,0]}[grain]; hi=np.array((.72,.66,.58))*tone*R.uniform(.85,1.1); WD.append(dict(L=Q@M.T+np.array(c),F=F0,P=Q[:,[ax[0],ax[1],ax[2]]]+np.array(sd)*.13,k=1.,hi=hi))
GY=-.12
for px in(5.035,6.005): board((px,GY,-.42),(.135,.15,2.75),(R.gauss(0,.010),R.gauss(0,.010),0),2,.9)
board((5.52,GY,.80),(1.52,.13,.15),(0,.012,0),0,.95); board((5.52,GY+.004,.30),(1.10,.075,.10),(0,-.01,0),0,.85)
for i,z in enumerate((-.70,-.505,-.31,-.115)): board((5.52+R.gauss(0,.004),GY+.012*(-1)**i*.3,z),(.875,.05,.188),(R.gauss(0,.01),R.gauss(0,.006),0),0,.8+.1*(i%2))
for px in(5.34,5.70): board((px,GY-.045,-.35),(.07,.035,.95),(0,0,R.gauss(0,.02)),2,.75)
board((5.52,GY-.02,.55),(.055,.055,.62),(0,0,0),2,.8); board((5.52,GY-.10,.985),(.40,.05,.05),(0,0,.08),0,.8)
for px in(5.035,6.005): board((px,GY-.092,.80),(.03,.05,.03),(0,0,0),1,.6,cell=.03)
Vw,Fw,Pw,Kw,Cw=merge(WD); Tw=np.concatenate([Fw[:,[0,1,2]],Fw[:,[0,2,3]]]); Nw=vnorm(Vw,Tw)
# —— 顏色：水邊、水簾後面的石頭是濕的 ——
wx=np.interp(V[:,0],xs,q1,left=0,right=0); wx=np.maximum(wx,np.interp(V[:,0],xg,q2,left=0,right=0)); under=np.clip((wx-.05)/.4,0,1)*np.clip((V[:,2]+1.45)/.1,0,1)*(V[:,1]<.55)*(V[:,2]<UP+.12); lvl=np.where(V[:,1]>0,UP,DN); nz=np.array([noise.noise(Vector(p)*3.1) for p in V]); damp=np.clip(1-(V[:,2]-lvl-.05-.07*nz)/.10,0,1); wet=np.maximum(under*.9,damp*.85); C=C*(1-.52*wet)[:,None]*np.array((1,1,1))
# 凹縫遮蔽：往外打幾條光線
def ao(V,N,T,rays=20,dist=.5):
    bv=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(int(i) for i in t) for t in T]); rs=np.random.default_rng(3); D=rs.normal(size=(rays,3)); D/=np.linalg.norm(D,axis=1)[:,None]; out=np.ones(len(V))
    for i in range(len(V)):
        n=Vector(N[i]); p=Vector(V[i])+n*.012; h=0
        for d in D:
            v=Vector(d); v=v if v.dot(n)>0 else -v; r=bv.ray_cast(p,v,dist); h+=(1-r[3]/dist) if r[0] else 0
        out[i]=1-h/rays
    return out
a=ao(V,N,F); C=C*(.30+.70*np.clip(a*1.15,0,1)**1.3)[:,None]; aw=ao(np.concatenate([Vw,V]),np.concatenate([Nw,N]),np.concatenate([Tw,TR+len(Vw)]),12,.35)[:len(Vw)]; Cw=Cw*(.4+.6*aw)[:,None]*np.where(Vw[:,2]<UP+.08,.5,1)[:,None]
# —— 寫檔：Blender (x,y,z) → Unity (x,z,y)，三角形反向 ——
Mw=np.array(WM)
def out(nm,V,N,T,u0,u1,col):
    W=V@Mw[:3,:3].T+Mw[:3,3]; NN=(N@Mw[:3,:3].T) if N is not None else np.tile((0,0,1.),(len(V),1)); W=W[:,[0,2,1]]; NN=NN[:,[0,2,1]]
    with open(O+nm+'.bin','wb') as f: f.write(struct.pack('<ii',len(W),len(T)*3)); [f.write(np.ascontiguousarray(q,'<f4').tobytes()) for q in(W,NN,u0,u1,col)]; f.write(np.ascontiguousarray(T[:,[0,2,1]],'<i4').tobytes())
    print('WEIR out',nm,len(W),len(T),flush=True)
tint=lambda C:np.c_[np.clip(C/1.25,0,1)**(1/2.2),np.ones(len(C))]
out('stones',V,N,TR,P[:,:2],np.c_[P[:,2],K],tint(C)); out('wood',Vw,Nw,Tw,Pw[:,:2],np.c_[Pw[:,2],Kw],tint(Cw))
# 遠看用的簡化版（影子也用它）
def simp(V,F,P,K,C,r):
    me=bpy.data.meshes.new('t'); me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in f) for f in F]); x=me.attributes.new('P','FLOAT_VECTOR','POINT'); x.data.foreach_set('vector',P.astype('f').ravel()); x=me.attributes.new('C','FLOAT_VECTOR','POINT'); x.data.foreach_set('vector',C.astype('f').ravel()); x=me.attributes.new('K','FLOAT','POINT'); x.data.foreach_set('value',K.astype('f')); o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=r; m.use_collapse_triangulate=True; q=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n=len(q.vertices); q.calc_loop_triangles(); g=lambda f,k,t: (f(t),t)[1]
    v=np.empty(n*3,'f'); q.vertices.foreach_get('co',v); t=np.empty(len(q.loop_triangles)*3,'i'); q.loop_triangles.foreach_get('vertices',t); p=np.empty(n*3,'f'); q.attributes['P'].data.foreach_get('vector',p); c=np.empty(n*3,'f'); q.attributes['C'].data.foreach_get('vector',c); k=np.empty(n,'f'); q.attributes['K'].data.foreach_get('value',k); bpy.data.objects.remove(o); return v.reshape(-1,3),t.reshape(-1,3),p.reshape(-1,3),k,c.reshape(-1,3)
v1,t1,p1,k1,c1=simp(V,F,P,K,C,.14); out('stones1',v1,vnorm(v1,t1),t1,p1[:,:2],np.c_[p1[:,2],k1],tint(c1))
out('sheet',SH[0],vnorm(SH[0],SH[1]),*SH[1:4],SH[4]); out('foam',FO[0],None,*FO[1:]); vv=SP[4].copy(); vv[:,:3]=(vv[:,:3]@Mw[:3,:3].T)[:,[0,2,1]]; out('splash',SP[0],None,SP[1],SP[2],SP[3],vv)
# —— 存 Blender 原檔 ——
def obj(nm,V,F): me=bpy.data.meshes.new(nm); me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in f) for f in F]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=bpy.data.objects.new(nm,me); bpy.context.scene.collection.objects.link(o); return o
obj('ZN03v8_Stones',V,F); obj('ZN03v8_Gate',Vw,Fw); obj('ZN03v8_Sheet',SH[0],SH[1]); obj('ZN03v8_Foam',FO[0],FO[1]); bpy.ops.wm.save_as_mainfile(filepath='D:/chengtian/4-素材與快取/a1-scene/zones/ZN03_Weir_v008.blend',compress=True); print('WEIR DONE',f'{time.time()-T0:.0f}s')
