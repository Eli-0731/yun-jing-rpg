# 草皮塊：每塊約 0.8 m，三種高度（短、中、高）各 3 款、3 級精細度；順著地面傾斜鋪滿。取代原本鏡頭前才有的密草
import numpy as np, struct, json, math
O='D:/chengtian/4-素材與快取/a2-plan/unity/out/'; Z=np.load('fields.npz',allow_pickle=True); Z=dict(Z.items()); import pathfix; X0,Y0,RES=float(Z['X0']),float(Z['Y0']),float(Z['RES']); R=np.random.default_rng(8)
_a,_b=Z['GZ'].shape; Z['GZ'],_,_u=pathfix.fix(*np.meshgrid(X0+np.arange(_a)*RES,Y0+np.arange(_b)*RES,indexing='ij'),Z['GZ'],Z['DP']); Z['WET']=Z['WET']*(1-_u); import joinfix as J; Z['GZ'],Z['AW']=J.prep(Z,Z['GZ'])
def lk(A,x,y):
    A=A.astype(np.float32); u=np.clip((x-X0)/RES,0,A.shape[0]-1.001); v=np.clip((y-Y0)/RES,0,A.shape[1]-1.001); i,j=u.astype(int),v.astype(int); u,v=u-i,v-j; return A[i,j]*(1-u)*(1-v)+A[i+1,j]*u*(1-v)+A[i,j+1]*(1-u)*v+A[i+1,j+1]*u*v
def vnoise(x,y,f,s): 
    g=np.random.default_rng(s).random((512,512)); a,b=x*f+200,y*f+200; i,j=np.floor(a).astype(int),np.floor(b).astype(int); u,v=a-i,b-j; u=u*u*(3-2*u); v=v*v*(3-2*v); i%=511; j%=511; return g[i,j]*(1-u)*(1-v)+g[i+1,j]*u*(1-v)+g[i,j+1]*(1-u)*v+g[i+1,j+1]*u*v
# 草色：從匯出的草抽樣
f=open(O+'ground.a2m','rb'); f.read(4); n,=struct.unpack('<i',f.read(4)); COL=None
for i in range(n):
    nl,nv,ni=struct.unpack('<iii',f.read(12)); nm=f.read(nl).decode(); P=np.frombuffer(f.read(nv*12),'<f4').reshape(-1,3); f.read(nv*12); C=np.frombuffer(f.read(nv*4),np.uint8).reshape(-1,4)[:,:3].astype(float); f.read(nv*8+ni*4)
    if nm.startswith('Grass_0') and nm.endswith('_L0'): COL=C if COL is None else np.concatenate([COL,C])
print('grass colour sRGB mean',COL.mean(0).round(1),'p10',np.percentile(COL,10,0).round(),'p90',np.percentile(COL,90,0).round())
def patch(kind,nb,seg,wid,seed):
    r=np.random.default_rng(seed); hr={'s':(.06,.135),'m':(.13,.26),'t':(.24,.46)}[kind]; P=[];N=[];C=[];F=[]; a=r.uniform(0,6.283,nb); d=np.sqrt(r.random(nb))*.52; bx,by=d*np.cos(a),d*np.sin(a); clump=r.uniform(-.5,.5,(14,2)); 
    if kind!='s': k=r.integers(14,size=nb); q=r.random(nb)<.7; bx=np.where(q,clump[k,0]+r.normal(0,.045,nb),bx); by=np.where(q,clump[k,1]+r.normal(0,.045,nb),by)
    h=r.uniform(*hr,nb)*r.uniform(.7,1.15,nb); th=r.uniform(0,6.283,nb); ln=r.uniform(.25,.95,nb); w=wid*r.uniform(.7,1.3,nb)*(1.25 if kind=='s' else 1.); c0=COL[r.integers(len(COL),size=nb)]; sel=np.abs(c0.sum(1)-COL.sum(1).mean())<95; c0[~sel]=COL.mean(0); dry=r.random(nb)<.10; c0[dry]=c0[dry]*[1.35,1.18,1.2]
    D=np.stack([np.cos(th),np.sin(th)],1); S=np.stack([-D[:,1],D[:,0]],1); T=[0,.5,1.] if seg==2 else [0,1.]; o=0
    for i in range(nb):
        b=len(P)
        for t in T:
            lean=h[i]*ln[i]*t**1.7; z=h[i]*(t-.18*ln[i]*t*t); cx,cy=bx[i]+D[i,0]*lean,by[i]+D[i,1]*lean; ww=w[i]*(1-.45*t if t<1 else 0)*.5; col=c0[i]*(.80+.46*t); al=.42+.58*t; nv=np.array([D[i,0]*-.35,D[i,1]*-.35,1.]); nv/=np.linalg.norm(nv)
            for sg in ((-1,1) if t<1 else (0,)): P.append((cx+S[i,0]*ww*sg,cy+S[i,1]*ww*sg,z-.012*(t==0))); N.append(nv); C.append((*np.clip(col,0,255),255*al))
        F+= [(b,b+1,b+3),(b,b+3,b+2),(b+2,b+3,b+4)] if seg==2 else [(b,b+1,b+2)]
    return np.array(P,np.float32),np.array(N,np.float32),np.array(C),np.array(F)
def clover(n,mode,size,seed):       # 三葉草：一枝三片葉，密密鋪一層；遠的改成一片大葉
    r=np.random.default_rng(seed); P=[];N=[];C=[];F=[]
    for i in range(n):
        a=r.uniform(0,6.283); d=math.sqrt(r.random())*.54; cx,cy=d*math.cos(a),d*math.sin(a); z=r.uniform(.045,.125); th=r.uniform(0,6.283); tl=r.normal(0,.22,2); nv=np.array([tl[0],tl[1],1.]); nv/=np.linalg.norm(nv); c=np.array([58,82,30.])*r.uniform(.72,1.28)*np.array([r.uniform(.9,1.15),1,r.uniform(.85,1.2)]); al=.45+.55*(z-.045)/.08; sz=size*r.uniform(.75,1.25)
        for j in range(3 if mode<2 else 1):
            t=th+j*2.094+r.normal(0,.08); D=np.array([math.cos(t),math.sin(t)]); S=np.array([-D[1],D[0]]); b=len(P); pts=[(0,0,-.004),(.62,.46,.002),(1.,0,-.003),(.62,-.46,.002)] if mode==0 else [(0,0,0),(.95,.5,0),(.95,-.5,0)] if mode==1 else [(-.6,-.5,0),(.6,-.5,0),(.6,.5,0),(-.6,.5,0)]
            for u,v,h in pts: q=(D*u+S*v)*sz; P.append((cx+q[0],cy+q[1],z+h-(q[0]*tl[0]+q[1]*tl[1]))); N.append(nv); C.append((*np.clip(c*(1.0 if u>.1 else .72),0,255),255*al))
            F+=[(b,b+1,b+2),(b,b+2,b+3)] if len(pts)==4 else [(b,b+1,b+2)]
    return np.array(P,np.float32),np.array(N,np.float32),np.array(C),np.array(F)
f=open(O+'lawn.a2m','wb'); f.write(b'A2M1'+struct.pack('<i',0)); nm=0; KN=[]; IN=[]; tot=0
def wr(name,m):
    global nm; P,N,C,F=m; b=name.encode(); f.write(struct.pack('<iii',len(b),len(P),F.size)+b+P[:,[0,2,1]].astype('<f4').tobytes()+N[:,[0,2,1]].astype('<f4').tobytes()+np.round(C).astype(np.uint8).tobytes()+np.zeros((len(P),2),'<f4').tobytes()+F[:,::-1].astype('<u4').tobytes()); nm+=1; return name
s=.52; gx,gy=np.meshgrid(np.arange(X0+2,X0+418,s),np.arange(Y0+2,Y0+368,s),indexing='ij'); x=gx.ravel()+R.uniform(-.2,.2,gx.size); y=gy.ravel()+R.uniform(-.2,.2,gy.size); u=R.random(len(x))
DRs=lambda x,y: np.where(y<-177,lk(Z['DR'],x-J.shift(y),y),np.abs(x-np.interp(y,[-200,-150,-124],[-7,-4,1])))
fade=np.where(y<-177,1,1-J._ss(-177,-154,y))*(~((x>-1.5)&(x<15.5)&(y>-177.5)))*(~((x>-1.5)&(x<79)&(y>-161.5)))       # 接縫以北：A2 的草漸漸變稀，混進 A1 的草；不長到 A1 的田裡
ok=(R.random(len(x))<fade)&(DRs(x,y)>2.78)&(lk(Z['DP'],x,y)>1.08)&(lk(Z['WET'],x,y)<.30)&((lk(Z['DH'],x,y)>1.85)|(y>-177))&(lk(Z['AW'],x,y)>.13)&(lk(Z['DHM'],x,y)>.25)&(lk(Z['YARD'],x,y)<.10+.45*u)&(lk(Z['BWM'],x,y)<.35+.5*u)&(lk(Z['DPN'],x,y)>.35); x,y=x[ok],y[ok]; z=lk(Z['GZ'],x,y); e=.35; nx=-(lk(Z['GZ'],x+e,y)-lk(Z['GZ'],x-e,y))/(2*e); ny=-(lk(Z['GZ'],x,y+e)-lk(Z['GZ'],x,y-e))/(2*e); nn=np.stack([nx,ny,np.ones_like(nx)],1); nn/=np.linalg.norm(nn,axis=1,keepdims=True); ok=nn[:,2]>.55; x,y,z,nn=x[ok],y[ok],z[ok],nn[ok]
hi=vnoise(x,y,.11,4)*.7+vnoise(x,y,.33,5)*.3+R.normal(0,.05,len(x)); kd=np.where(hi>.68,2,np.where(hi>.52,1,0)); vr=R.integers(3,size=len(x)); near=np.minimum.reduce([DRs(x,y)-2.5,lk(Z['DP'],x,y)-.75,lk(Z['AW'],x,y)*3+.2]); sc=np.clip(near/.55,.55,1)*R.uniform(.92,1.2,len(x)); a=R.uniform(0,6.283,len(x)); t=np.stack([np.cos(a),np.sin(a),0*a],1); t-=nn*(t*nn).sum(1)[:,None]; t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(nn,t); M=np.zeros((len(x),3,4),np.float32); hs=sc*np.where(near<.3,.75,1); M[:,:,0]=t*sc[:,None]; M[:,:,1]=b*sc[:,None]; M[:,:,2]=nn*hs[:,None]; M[:,0,3]=x; M[:,1,3]=y; M[:,2,3]=z
GJ=json.load(open(O+'ground.json',encoding='utf-8')); GX_=np.fromfile(O+'ground.inst','<f4').reshape(-1,12); pp=np.concatenate([GX_[k['start']:k['start']+k['count']][:,[3,11]] for k in GJ['kinds'] if k['name'] in ('Grass_14','Grass_15','Grass_16','Grass_17','Grass_18')]); H,_,_=np.histogram2d(pp[:,0],pp[:,1],bins=[np.arange(X0,X0+421),np.arange(Y0,Y0+371)]); from scipy.ndimage import gaussian_filter as gf_; H=gf_(H,.8)
hc=H[np.clip((x-X0).astype(int),0,H.shape[0]-1),np.clip((y-Y0).astype(int),0,H.shape[1]-1)]; cn_=vnoise(x,y,.085,14)*.62+vnoise(x,y,.29,15)*.38+R.normal(0,.085,len(x)); CLV=((cn_>.73)|((hc>9)&(cn_>.46)))&(near>.5); print('clover share',round(float(CLV.mean()),3)); kd=np.where(CLV&(R.random(len(x))<.60),9,np.where(CLV,0,kd))
for v in range(3):
    q=CLV&(vr==v); L=[clover(250,0,.036,70+v),clover(150,1,.040,80+v),clover(54,2,.066,90+v),clover(15,2,.125,95+v)]; name='Lawn_c%d'%v; ls=[wr(name+'_L%d'%i,m) for i,m in enumerate(L)]; m=M[q].reshape(-1,3,4)[:,[0,2,1]][:,:,[0,2,1,3]].reshape(-1,12)
    KN.append(dict(name=name,mat='clover',lods=ls,thr=[1/11.,1/27.,1/58.,1/150.],thrdist=1,leafy=True,shadow=False,size=1.,start=sum(len(i) for i in IN),count=int(q.sum()),collide=None,tris=[len(l[3]) for l in L])); IN.append(m)
for ki,k in enumerate('smt'):
    for v in range(3):
        q=(kd==ki)&(vr==v); L=[patch(k,{'s':760,'m':540,'t':340}[k],2,{'s':.0098,'m':.0108,'t':.0118}[k],ki*10+v),patch(k,{'s':420,'m':300,'t':200}[k],1,{'s':.0125,'m':.0125,'t':.0125}[k],ki*10+v),patch(k,{'s':110,'m':84,'t':64}[k],1,{'s':.030,'m':.030,'t':.030}[k],ki*10+v),patch(k,{'s':16,'m':14,'t':12}[k],1,{'s':.075,'m':.075,'t':.070}[k],ki*10+v)]; name='Lawn_%s%d'%(k,v); ls=[wr(name+'_L%d'%i,m) for i,m in enumerate(L)]; m=M[q].reshape(-1,3,4)[:,[0,2,1]][:,:,[0,2,1,3]].reshape(-1,12)
        KN.append(dict(name=name,mat='grass',lods=ls,thr=[1/11.,1/27.,1/58.,1/150.],thrdist=1,leafy=True,shadow=False,size=1.,start=sum(len(i) for i in IN),count=int(q.sum()),collide=None,tris=[len(l[3]) for l in L])); IN.append(m)
f.seek(4); f.write(struct.pack('<i',nm)); f.close(); np.concatenate(IN).astype('<f4').tofile(O+'lawn.inst'); json.dump(dict(kinds=KN),open(O+'lawn.json','w')); print([(k['name'],k['count'],k['tris']) for k in KN],sum(k['count'] for k in KN)); lin=((COL/255+.055)/1.055)**2.4; print('lin mean',lin.mean(0).round(4))
