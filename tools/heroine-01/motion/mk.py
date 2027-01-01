# 12/25 動作工具 mk：每個部位各自一條曲線；腳踩住地面；手臂用 arm_v26 的人體限制解算；布料不烘（遊戲裡即時算）
import bpy,numpy as np,math,sys,json,re
from mathutils import Vector as V,Matrix,Quaternion as Q
D='D:/chengtian/1-進行中/player-trial/tripo_export_v1/'; FPS=60
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene; B=A.data.bones; PB=A.pose.bones; M='mixamorig:'
N=lambda v:np.array(v,float); nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
H0={b.name:N(b.head_local) for b in B}; R0={b.name:N(b.matrix_local.to_3x3()) for b in B}; T0_={b.name:N(b.tail_local) for b in B}
sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
_s=open(D+'arm_v26.py',encoding='utf-8').read(); exec(_s[_s.index('def fr(a,h)'):_s.index('acts=[')]); exec(_s[_s.index("def clav(O,s)"):_s.index('def solveL(')]); b00R=geo['Right']['b00']
def gauss(x,s,cyc):   # 短循環也能用
    r=int(3*s)+1; k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum(); n=len(x)
    if cyc: per=n-1; idx=np.mod(np.arange(-r,n+r),per)
    else: idx=np.clip(np.arange(-r,n+r),0,n-1)
    y=x[idx]; return np.stack([np.convolve(y[:,i],k,'valid') for i in range(y.shape[1])],1)
print('MK rest',{q:[round(float(z),3) for z in H0[M+q]] for q in ('Hips','Spine','Spine1','Spine2','Neck','Head','LeftArm','LeftHand','LeftUpLeg','LeftLeg','LeftFoot','LeftToeBase')},'arm',geo['Left']['l1']+geo['Left']['l2'])
RX=lambda a:rotv(np.broadcast_to(N((1,0,0)),np.shape(a)+(3,)),np.radians(a)); RY=lambda a:rotv(np.broadcast_to(N((0,1,0)),np.shape(a)+(3,)),np.radians(a)); RZ=lambda a:rotv(np.broadcast_to(N((0,0,1)),np.shape(a)+(3,)),np.radians(a))
# 約定：x 左正、f 前（-y）、z 上。yaw 正＝往左轉；pitch 正＝往前彎；roll 正＝往左倒
YAW=lambda a:RZ(a); PIT=lambda a:RX(a); ROL=lambda a:RY(a)
w3=lambda x:np.stack([x[...,0],-x[...,1],x[...,2]],-1)      # (x,f,z) → 世界
def dirv(az,el): a,e=np.radians(az),np.radians(el); return np.stack([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)],-1)
# ---- 曲線 ----
def curve(keys,t,T=None,mode='s'):
    ks=sorted(keys,key=lambda k:k[0]); x=np.array([k[0] for k in ks],float); y=np.array([np.atleast_1d(np.array(k[1],float)) for k in ks])
    if len(x)==1: return np.repeat(y,len(t),0)
    if T: 
        if abs(x[-1]-x[0]-T)<1e-6: x,y=x[:-1],y[:-1]
        x=np.concatenate([x-T,x,x+T]); y=np.concatenate([y,y,y])
    h=np.diff(x)[:,None]; g=np.diff(y,axis=0)/h; m=np.zeros_like(y)
    if mode=='p':
        ok=g[:-1]*g[1:]>0; w1=2*h[1:]+h[:-1]; w2=h[1:]+2*h[:-1]
        with np.errstate(all='ignore'): mm=(w1+w2)/(w1/g[:-1]+w2/g[1:])
        m[1:-1]=np.where(ok,mm,0)
    else:
        m[1:-1]=(g[:-1]*h[1:]+g[1:]*h[:-1])/(h[1:]+h[:-1])
        lim=3*np.minimum(np.abs(g[:-1]),np.abs(g[1:]))+ .25*np.maximum(np.abs(g[:-1]),np.abs(g[1:])); m[1:-1]=np.clip(m[1:-1],-lim,lim)
    if not T: m[0]=0; m[-1]=0
    tt=np.clip(t,x[0],x[-1]); i=np.clip(np.searchsorted(x,tt,side='right')-1,0,len(x)-2); hh=h[i]; q=((tt-x[i])/hh[:,0])[:,None]
    return (1+2*q)*(1-q)**2*y[i]+q*(1-q)**2*hh*m[i]+q*q*(3-2*q)*y[i+1]+q*q*(q-1)*hh*m[i+1]
DEF=dict(hp=(0,0,0),hr=(0,0,0),ch=(0,0,0),hd=(0,0,0),lf=(.040,0,0,6,0),rf=(-.040,0,0,-6,0),rg=(-.12,.03,-.25),bl=(0,-60),lw=(.13,.03,-.24),rw=(-.13,.03,-.24),lo=(10,-12,0),ro=(10,-12,0),le=(0,),re=(0,),air=(0,),ra=(-35,-60,.95),wk=(8,20),la=(40,-50,.9),aw=(-.3,.1,-.8),bw=(-.3,.8,-.3))
#   hp 髖位移 x,f,z｜hr 髖 yaw,pitch,roll｜ch 胸（世界）yaw,pitch,roll｜hd 頭（世界）yaw,pitch,roll｜lf/rf 腳 x,f,z,yaw,pitch｜rg 握劍點、lw/rw 手腕（胸前座標）｜bl 劍方向 az,el（世界）
#   lo/ro 手腕姿勢 後仰/內收, 扭轉, 側偏｜le/re 手肘外張角
LAG=dict(hp=0,hr=0,ch=.03,hd=.05,rg=.04,bl=.045,lw=.06,rw=.06,lo=.08,ro=.08,le=.05,re=.05,lf=0,rf=0,air=0,ra=.035,wk=.05,la=.05,aw=.030,bw=.036)
FI={}
def fingers():
    a=bpy.data.actions['Sword_Idle']; A.animation_data.action=a; A.animation_data.action_slot=a.slots[0]; sc.frame_set(1); names=[b.name for b in B if re.search(r'Hand(Thumb|Index|Middle|Ring|Pinky)\d',b.name)]
    q={n:N(PB[n].matrix_basis.to_quaternion()) for n in names}; Smx=np.diag([-1.,1,1]); mir=lambda n:n.replace('Left','#').replace('Right','Left').replace('#','Right')
    def arm(n,qq): return R0[n]@N(Q(qq).to_matrix())@R0[n].T
    def loc(n,L): return quat(R0[n].T@L@R0[n])
    gripR={n:q[n] for n in names if 'Right' in n}; sfL={n:q[n] for n in names if 'Left' in n}
    full={}; 
    for n in gripR: full[n]=gripR[n]; full[mir(n)]=loc(mir(n),Smx@arm(n,gripR[n])@Smx)
    sf={}; 
    for n in sfL: sf[n]=sfL[n]; sf[mir(n)]=loc(mir(n),Smx@arm(n,sfL[n])@Smx)
    I=N((1,0,0,0)); sl=lambda a,f:N(Q(I).slerp(Q(a if a[0]>=0 else -a),f))
    k=dict(Thumb=.25,Index=.14,Middle=.22,Ring=.29,Pinky=.34); op=dict(Thumb=.1,Index=.0,Middle=.05,Ring=.08,Pinky=.05); sc_=dict(Thumb=.55,Index=.62,Middle=.7,Ring=.74,Pinky=.78)
    typ=lambda n:re.search(r'(Thumb|Index|Middle|Ring|Pinky)',n)[1]
    FI.update(grip=full,sf=sf,relax={n:sl(full[n],k[typ(n)]) for n in full},open={n:sl(full[n],op[typ(n)]) for n in full},hold={n:sl(full[n],sc_[typ(n)]) for n in full}); A.animation_data.action=None
fingers()
# 12/25 手指重做：每節用真實彎曲角（度），手指併攏；拇指沿用握劍姿勢的一部分
def finger_pose(cv,thumb,fan=0.):
    out={b:N((1.,0,0,0)) for b in FI['grip']}; fs=('Index','Middle','Ring','Pinky')
    for s in ('Left','Right'):
        g=geo[s]; d=g['d0']; p=nz(g['pn']-d*(d@g['pn'])); l=nz(np.cross(d,p)); r=lambda f,i:nz(T0_[M+s+'Hand'+f+str(i)]-H0[M+s+'Hand'+f+str(i)]); s0=math.asin(float(r('Middle',1)@l)); si=np.sign((H0[M+s+'HandIndex1']-H0[M+s+'HandPinky1'])@l)
        for j,f in enumerate(fs):
            G=np.eye(3); c=0; sp=s0+math.radians(si*fan*(1-j))
            for i in (1,2,3):
                b=M+s+'Hand'+f+str(i); c+=math.radians(cv[j][i-1]); t=math.cos(sp)*(math.cos(c)*d+math.sin(c)*p)+math.sin(sp)*l; Gn=align(r(f,i),t); out[b]=quat(R0[b].T@(G.T@Gn)@R0[b]); G=Gn
        for i in (1,2,3): b=M+s+'HandThumb'+str(i); q=FI['grip'][b]; q=q if q[0]>=0 else -q; out[b]=N(Q((1,0,0,0)).slerp(Q(q),thumb))
    return out
FI.update(relax=finger_pose([(12,20,10),(18,25,13),(23,28,15),(27,30,16)],.32),open=finger_pose([(3,8,4),(14,18,9),(16,18,8),(9,12,6)],.28,1.5),flat=finger_pose([(5,12,6),(7,14,8),(9,16,9),(11,17,9)],.38),half=finger_pose([(34,46,24),(40,50,27),(44,52,28),(48,52,28)],.55),hold=finger_pose([(46,58,30),(52,62,32),(56,64,34),(60,64,34)],.62))
SCM=N((.100,-.062,.640)); SCD=nz(N((.045,.80,-.56)))   # 劍鞘口、往鞘尾的方向（跟遊戲裡的掛點同一組數字）
def scab_wrist(HP,Dh):
    fd=dirv(-16,-34); pd=dirv(-90,-10); w=SCM+SCD*.050+N((.020,0,-.004))-fd*.047-H0[M+'Hips']; r=lambda v:np.einsum('nij,j->ni',Dh,v); return HP+r(w),r(pd),r(fd)
print('MK fingers',len(FI['grip']))
import os; LEW=float(os.environ.get('LEW','8')); ELB=[]; name_=['']
def solveFree(O,s,Wt,offs,elb,cyc=False,orient=None,drag=1.0,pole=None):
    """不拿劍的手：手腕位置 Wt，姿勢 offs=(後仰,扭轉,側偏)；手腕跟著速度慢半拍甩。orient=(手心方向,手指方向,權重) 時直接指定"""
    g=geo[s]; sg=1 if s=='Left' else -1; n=len(O); Oq=[dict(r) for r in O]
    for i in range(n): Oq[i][M+s+'Hand']=(Wt[i],None)
    Ds,S,ch=clav2(Oq,s,Wt); W=Wt; nn=nz(W-S); pr=np.array([prefer(c,s) for c in ch]); pr=nz(pr+np.einsum('nij,j->ni',ch,N((sg,0,0)))*np.tan(np.radians(elb))[:,None])
    if pole is not None: pr=nz(pr*(1-pole[1])+pole[0]*pole[1])
    e=nz(pr-nn*(nn*pr).sum(1,keepdims=True)); e=nz(gauss(e,3,cyc)); Ep,W,u,f,h,ex=elbow(S,W,e,g); Df=fr(f,h)@fr(g['f0'],g['hf']).T
    if s=='Left': ELB.append((name_[0],np.round(np.array(Ep[n//2])-S[n//2],3)))
    vel=np.gradient(W,axis=0)*FPS; vel=vel-gauss(vel,18,cyc)*.6; loc=np.einsum('nji,nj->ni',Df,vel); fxT=np.clip(-(loc@g['pn'])*26*drag,-34,30)-offs[:,0]; dvT=np.clip(-(loc@g['b00'])*14*drag,-14,14)+offs[:,2]; x=np.array([fxT[0],dvT[0]]); vv=np.zeros(2); w0=2*np.pi*3.0; T2=np.stack([fxT,dvT],1)
    for rep in range(2 if cyc else 1):
        out=[]
        for k in range(n):
            for _ in range(4): vv+=(w0*w0*(T2[k]-x)-2*.65*w0*vv)/240; x=x+vv/240
            out.append(x.copy())
    out=np.array(out); tau=(offs[:,1]-out[:,0]*.25)*sg
    Dh=Df@rotv(np.broadcast_to(g['fl'],(n,3)),np.radians(out[:,0]))@rotv(np.broadcast_to(g['dv'],(n,3)),np.radians(out[:,1]))@rotv(np.broadcast_to(g['f0'],(n,3)),np.radians(tau))
    if orient is not None:
        pd,fd,wt=orient; fd=nz(fd); pd=nz(pd-fd*(pd*fd).sum(1,keepdims=True)); Dt=np.stack([fd,pd,np.cross(fd,pd)],-1)@np.stack([g['d0'],nz(g['pn']-g['d0']*(g['pn']@g['d0'])),np.cross(g['d0'],nz(g['pn']-g['d0']*(g['pn']@g['d0'])))],-1).T
        qa,qb=quat(Dh),quat(Dt); qb=np.where((qa*qb).sum(1,keepdims=True)<0,-qb,qb); Dh=q2m(nz(qa*(1-wt)[:,None]+qb*wt[:,None]))
    return dict(Ds=Ds,u=u,f=f,h=h,Dh=Dh,E=Ep,ex=ex)
def clav2(O,s,W):
    g=geo[s]; n=len(O); ch=np.array([r[M+'Spine2'][1] for r in O]); cp=np.array([r[M+'Spine2'][0] for r in O]); c0=H0[M+s+'Shoulder']; C=cp+np.einsum('nij,j->ni',ch,c0-H0[M+'Spine2']); S=C+np.einsum('nij,j->ni',ch,g['S0']-c0)
    d=np.einsum('nji,nj->ni',ch,nz(W-S)); sg=1 if s=='Left' else -1; el=np.degrees(np.arcsin(np.clip(d[:,2],-1,1))); fw=-d[:,1]; rc=np.clip((np.linalg.norm(W-S,axis=1)/(g['l1']+g['l2'])-.55)/.4,0,1); x=gauss(np.stack([np.clip((el+35)*.27,-10,28),np.clip(fw*20,-15,19)*(.35+.65*rc)],1),3,False)
    Rl=rotv(np.broadcast_to(N((0,-sg,0)),(n,3)),np.radians(x[:,0]))@rotv(np.broadcast_to(N((0,0,-sg)),(n,3)),np.radians(x[:,1])); Dn=ch@Rl; return Dn,C+np.einsum('nij,j->ni',Dn,g['S0']-c0),ch
def clav(O,s): return clav2(O,s,np.array([r[M+s+'Hand'][0] for r in O]))
# ---- 腿 ----
LG={}
for s in ('Left','Right'):
    p=lambda n:H0[M+s+n]; u0,f0=nz(p('Leg')-p('UpLeg')),nz(p('Foot')-p('Leg')); hx=N((-1,0,0)); LG[s]=dict(l1=np.linalg.norm(p('Leg')-p('UpLeg')),l2=np.linalg.norm(p('Foot')-p('Leg')),u0=u0,f0=f0,hu=nz(np.cross(u0,np.cross(hx,u0))),hf=nz(np.cross(f0,np.cross(hx,f0))),ank=p('Foot'),ball=N((p('ToeBase')[0],p('ToeBase')[1],0)),heel=N((p('Foot')[0],p('Foot')[1]+.022,0)))
def leg(s,HP,Dh,ft):
    g=LG[s]; n=len(ft); yaw,pit=ft[:,3],ft[:,4]; Rf=YAW(yaw)@PIT(pit); base=w3(ft[:,:3]); a0=g['ank']-N((g['ank'][0],g['ank'][1],0)); bl=g['ball']-N((g['ank'][0],g['ank'][1],0)); he=g['heel']-N((g['ank'][0],g['ank'][1],0)); pv=np.where(pit[:,None]>0,bl,he)
    ank=base+np.einsum('nij,nj->ni',YAW(yaw),pv)+np.einsum('nij,nj->ni',Rf,a0-pv); hj=HP+np.einsum('nij,j->ni',Dh,H0[M+s+'UpLeg']-H0[M+'Hips'])
    d=ank-hj; L=np.linalg.norm(d,axis=1,keepdims=True); mx=(g['l1']+g['l2'])*.9965; over=np.maximum(L-mx,0)[:,0]; L2=np.minimum(L,mx); nn=d/L; ank=hj+nn*L2
    fwd=np.einsum('nij,j->ni',YAW(yaw*.75+0),N((0,-1,0))); fh=np.einsum('nij,j->ni',Dh,N((0,-1,0))); pole=nz(fwd*.65+fh*.55); a=(g['l1']**2-g['l2']**2+L2**2)/(2*L2); hh=np.sqrt(np.maximum(g['l1']**2-a**2,0)); e=nz(pole-nn*(pole*nn).sum(1,keepdims=True)); K=hj+nn*a+e*hh
    u,f=nz(K-hj),nz(ank-K); hinge=nz(np.cross(nn,e)); sgn=np.sign((np.cross(g['u0'],N((0,-1,0)))@g['hu'])); hinge=hinge*sgn
    Du=fr(u,hinge)@fr(g['u0'],g['hu']).T; Dl=fr(f,hinge)@fr(g['f0'],g['hf']).T; toe=np.where((pit>0)[:,None,None],YAW(yaw)@PIT(np.clip(pit-55,0,30)+np.where(ft[:,2]>.012,np.minimum(pit,40)*.7,0)),Rf); return Du,Dl,Rf,toe,over,ank
def bake(name,DD,hips,keep=None):
    n=len(hips); src=bpy.data.actions['Sword_Idle']; old=bpy.data.actions.get(name); 
    act=src.copy(); 
    if old: old.name=name+'_old'; bpy.data.actions.remove(old)
    act.name=name; act.use_fake_user=True; cb=act.layers[0].strips[0].channelbags[0]
    for fc in list(cb.fcurves): cb.fcurves.remove(fc)
    def put(path,arr):
        for c in range(arr.shape[1]):
            fc=cb.fcurves.new(path,index=c); fc.keyframe_points.add(n); co=np.empty(n*2); co[::2]=np.arange(1,n+1); co[1::2]=arr[:,c]; fc.keyframe_points.foreach_set('co',co); fc.update()
    put(f'pose.bones["{M}Hips"].location',(hips-H0[M+'Hips'])@R0[M+'Hips'])
    for bn,v in DD.items():
        if isinstance(v,tuple): Dc,Dp=v; R=R0[bn]; q=quat(np.einsum('ji,njk,nkl,lm->nim',R,np.swapaxes(Dp,1,2),Dc,R))
        else: q=v
        for k in range(1,n):
            if q[k]@q[k-1]<0: q[k]=-q[k]
        PB[bn].rotation_mode='QUATERNION'; put(f'pose.bones["{bn}"].rotation_quaternion',q)
def build(name,T,keys,cyc=False,armed=True,rf=None,lf_=None,orL=None,orR=None,root=None,drag=1.0,extra=None,quiet=False,rel=False,frel=False,wf=False,info=None,scab=None,sheath=None,poleL=None,poleR=None,spin=None,wipe=None):
    """keys: [(t,{通道:值})]；rf/lf_: 手指 [(t,'grip')]；orL/orR: [(t,(手心az,el),(手指az,el),權重)]"""
    name_[0]=name; n=int(round(T*FPS))+1; t=np.arange(n)/FPS; C={}
    for ch in DEF:
        k=[(a,d[ch]) for a,d in keys if ch in d] or [(0,DEF[ch])]; lag=LAG[ch]*(0 if ch in ('lf','rf') else 1); tt=t-lag if cyc else np.maximum(t-lag*np.clip(t/.15,0,1),0); C[ch]=curve(k,np.mod(tt,T) if cyc else tt,T if cyc else None,'p' if ch in ('lf','rf') else 's')
    if extra: extra(t,C)
    if rel: C['bl'][:,0]+=C['ch'][:,0]
    if wf:   # 腳寫的是世界位置：扣掉角色往前走的量
        rt=curve(root,t,None,'p')[:,0]; C['lf'][:,1]-=rt; C['rf'][:,1]-=rt
    if frel:   # 腳的位置跟著髖轉（旋身用）
        for k in ('lf','rf'): q=np.einsum('nij,nj->ni',YAW(C['hr'][:,0]*FR(t)),w3(C[k][:,:3])); C[k][:,0]=q[:,0]; C[k][:,1]=-q[:,1]; C[k][:,2]=q[:,2]; C[k][:,3]+=C['hr'][:,0]*FR(t)
    C['hp'][:,2]+=C['air'][:,0]; C['lf'][:,2]+=C['air'][:,0]; C['rf'][:,2]+=C['air'][:,0]
    I=np.repeat(np.eye(3)[None],n,0); HP=H0[M+'Hips']+w3(C['hp']); Dh=YAW(C['hr'][:,0])@PIT(C['hr'][:,1])@ROL(C['hr'][:,2])
    # 腿搆不到就自動把髖放低一點（平滑）
    for _ in range(3):
        ov=np.maximum(leg('Left',HP,Dh,C['lf'])[4],leg('Right',HP,Dh,C['rf'])[4])
        if ov.max()<.0008: break
        HP[:,2]-=gauss(np.minimum(ov*1.5,.05)[:,None],3,cyc)[:,0]*1.25
    X={}; a,b=C['hr'],C['ch']; pos={'Hips':HP}; DDn={'Hips':Dh}; prev='Hips'
    for bn,w in (('Spine',.25),('Spine1',.6),('Spine2',1.0)): v=a*(1-w)+b*w; DDn[bn]=YAW(v[:,0])@PIT(v[:,1])@ROL(v[:,2]); pos[bn]=pos[prev]+np.einsum('nij,j->ni',DDn[prev],H0[M+bn]-H0[M+prev]); prev=bn
    for bn,w in (('Neck',.45),('Head',1.0)): v=b*(1-w)+C['hd']*w; DDn[bn]=YAW(v[:,0])@PIT(v[:,1])@ROL(v[:,2]); pos[bn]=pos[prev]+np.einsum('nij,j->ni',DDn[prev],H0[M+bn]-H0[M+prev]); prev=bn
    ang=any('ra' in d for a_,d in keys); FD=DDn['Spine2']
    wv=any('bw' in d for a_,d in keys)
    if wv:   # 描圖用：手臂、劍直接寫世界方向（左,前,上），換回胸口座標再套人體極限
        av=np.einsum('nji,nj->ni',FD,w3(C['aw'])); L_=np.linalg.norm(av,axis=1); u_=av/np.maximum(L_,1e-6)[:,None]; az=np.degrees(np.arctan2(u_[:,0],-u_[:,1])); C['ra']=np.stack([np.where(az>150,az-360,az),np.degrees(np.arcsin(np.clip(u_[:,2],-1,1))),np.clip(L_,.45,1.04)],1)
    if ang:   # 人體極限
        a_,e_=C['ra'][:,0],C['ra'][:,1]; lim=np.interp(e_,[-20,0,25,60],[52,46,30,22]); hi=np.where(e_>62,180,lim); C['ra'][:,0]=np.where(a_>hi,hi+(a_-hi)*.15,a_); C['ra'][:,0]=np.maximum(C['ra'][:,0],-112)
        a_,e_=C['la'][:,0],C['la'][:,1]; back=a_>92; hi=np.interp(e_,[-60,-30,0,20],[150,125,110,104]); C['la'][:,0]=np.where(a_>hi,hi+(a_-hi)*.15,a_); C['la'][:,1]=np.where(back&(e_>12),12+(e_-12)*.25,e_); low=np.interp(e_,[-20,0,25,60],[52,46,30,22]); C['la'][:,0]=np.maximum(C['la'][:,0],-low)
    def armpt(s,c,L): sh=geo[s]['S0']-H0[M+'Spine2']; return pos['Spine2']+np.einsum('nij,nj->ni',FD,sh+dirv(c[:,0],c[:,1])*(c[:,2:3]*L))
    def reach(s,c,L):   # 肩膀抬起後重新對準：從真正的肩關節量伸展度，手臂才會打直
        p_=armpt(s,c,L); dr=np.einsum('nij,nj->ni',FD,dirv(c[:,0],c[:,1]))
        for _ in range(3): _d,S_,_c=clav2(O,s,p_); p_=S_+dr*(c[:,2:3]*L)
        return p_
    cy=YAW(C['ch'][:,0])@PIT(C['ch'][:,1]*.6)@ROL(C['ch'][:,2]*.6); at=lambda c:pos['Spine2']+np.einsum('nij,nj->ni',cy,w3(c))
    O=[{M+'Spine2':(pos['Spine2'][i],DDn['Spine2'][i]),M+'Hips':(HP[i],Dh[i])} for i in range(n)]; DD={M+k:(DDn[k],DDn[p] if p else I) for k,p in (('Hips',None),('Spine','Hips'),('Spine1','Spine'),('Spine2','Spine1'),('Neck','Spine2'),('Head','Neck'))}
    def orient(K):
        if not K: return None
        kk=sorted(K,key=lambda z:z[0]); return tuple([nz(curve([(z[0],dirv(*z[i])) for z in kk],t,T if cyc else None)) for i in (1,2)]+[np.clip(curve([(z[0],z[3]) for z in kk],t,T if cyc else None)[:,0],0,1)])
    def hands(s,sol):
        g=geo[s]; Dup=fr(sol['u'],sol['h'])@fr(g['u0'],g['hu']).T; Df=fr(sol['f'],sol['h'])@fr(g['f0'],g['hf']).T; tu=twist(np.swapaxes(sol['Ds'],1,2)@Dup,g['u0']); tau=twist(np.swapaxes(Df,1,2)@sol['Dh'],g['f0']); ro=lambda DD_,ax,an:DD_@rotv(np.broadcast_to(ax,(n,3)),np.radians(an)); p=M+s
        DD.update({p+'Shoulder':(sol['Ds'],DDn['Spine2']),p+'Arm':(Dup,sol['Ds']),f'armTw_{s}':(ro(Dup,g['u0'],-tu*.7),Dup),p+'ForeArm':(Df,Dup),f'foreTw1_{s}':(ro(Df,g['f0'],tau*.38),Df),f'foreTw2_{s}':(ro(Df,g['f0'],tau*.8),Df),f'silk_{s}':(Df,Df),p+'Hand':(sol['Dh'],Df)}); return tau,tu
    PL=lambda v: None if v is None else (np.einsum('nij,j->ni',cy,nz(N(v))),np.ones((n,1)))   # 手肘方向：x 左正、y 後正、z 上正
    rep=''
    if armed:
        Gp=at(C['rg']); bd=dirv(C['bl'][:,0],C['bl'][:,1])
        if ang: Gp=reach('Right',C['ra'],.300); bd=nz(np.einsum('nij,nj->ni',FD,dirv(C['ra'][:,0]+C['wk'][:,0],C['ra'][:,1]+C['wk'][:,1])))
        if wv: bd=nz(w3(C['bw']))
        if sheath:   # 握柄沿著劍鞘的軸線進出：(時間, 抽出多少, 權重)
            q=curve([(k[0],k[1:]) for k in sheath],t,None,'p'); wq=np.clip(q[:,1:2],0,1); rr=lambda v:np.einsum('nij,j->ni',Dh,v); Ps=HP+rr(SCM-H0[M+'Hips'])-rr(SCD)*(.0855+q[:,:1]); Gp=Gp*(1-wq)+Ps*wq; bd=nz(bd*(1-wq)+rr(SCD)*wq)
            # 檢查：劍身離身體軸線（骨盆～胸）多近
            tt_=np.linspace(0,.52,14); L_=Gp[:,None]+bd[:,None]*tt_[None,:,None]; a_=HP; b_=pos['Spine2']; ab=b_-a_; u_=np.clip(np.einsum('nki,ni->nk',L_-a_[:,None],ab)/(ab*ab).sum(1)[:,None],-.6,1); dd=np.linalg.norm(L_-(a_[:,None]+ab[:,None]*u_[...,None]),axis=2).min(1); print('CLR',name,'blade-body min %.3f at t=%.2f'%(dd.min(),dd.argmin()/FPS),[round(float(x),3) for x in dd[::6]])
        for i in range(n): O[i]['weapon_R']=(Gp[i],align(b00R,bd[i])); O[i][M+'RightHand']=(Gp[i],None)
        sR=solveR(O,cyc=cyc); 
        try: unwind(sR)
        except Exception as e: print('MK unwind',e)
        tr=hands('Right',sR); Wp=sR['Dh']@np.array([rotv(sR['tax'],x) for x in sR['gam']])
        if sheath:   # 進出鞘那段：劍身強制對準劍鞘
            ac=np.einsum('nij,j->ni',Wp,b00R); k_=np.clip(gauss(wq,2,False),0,1); tgt=nz(ac*(1-k_)+rr(SCD)*k_); Wp=np.array([align(ac[i],tgt[i]) for i in range(n)])@Wp
        if spin:   # 挽劍花：劍繞著手轉（轉軸略往外倒，劍不會掃到裙子）
            sa=curve(spin,t,None,'p')[:,0]; ax=nz(N((math.cos(math.radians(25)),0,-math.sin(math.radians(25))))); Wp=rotv(np.broadcast_to(ax,(n,3)),np.radians(sa))@Wp
        DD['weapon_R']=(Wp,sR['Dh']); rep+='R[%d..%d] off%.0f '%(tr[0].min(),tr[0].max(),sR['devB'].max())
    else:
        sR=solveFree(O,'Right',at(C['rw']),C['ro'],C['re'][:,0],cyc,orient(orR),drag,PL(poleR)); tr=hands('Right',sR); DD['weapon_R']=(I,I); rep+='R[%d..%d] '%(tr[0].min(),tr[0].max())
    WL=reach('Left',C['la'],.258) if ang else at(C['lw']); oL=orient(orL); pole=PL(poleL)
    if wipe:   # 抹劍：左手兩指貼著劍身滑，wipe=[(時間, 離劍柄多遠, 權重)]
        q=curve([(k[0],k[1:]) for k in wipe],t,None,'p'); wq=np.clip(q[:,1:2],0,1); bl=np.einsum('nij,j->ni',Wp,b00R); pt=Gp+bl*q[:,:1]
        cd=np.stack([-np.sin(np.radians(C['ch'][:,0])),np.cos(np.radians(C['ch'][:,0])),np.zeros(n)],1); lf0=N((0,0,0)); fwd_=np.einsum('nij,j->ni',YAW(C['ch'][:,0]),N((0,-1,0))); rt_=np.einsum('nij,j->ni',YAW(C['ch'][:,0]),N((-1,0,0)))
        pdw=nz(-fwd_+rt_*.10+N((0,0,-.12))); fdw=nz(rt_*.86+N((0,0,.50))+fwd_*.10); fdw=nz(fdw-pdw*(fdw*pdw).sum(1,keepdims=True)); Ww=pt-fdw*.104-pdw*.016; WL=WL*(1-wq)+Ww*wq
        oL=(pdw,fdw,wq[:,0]) if oL is None else (nz(oL[0]*(1-wq)+pdw*wq),nz(oL[1]*(1-wq)+fdw*wq),np.maximum(oL[2]*(1-wq[:,0]),wq[:,0]))
    if scab is None and lf_ and any(k[1]=='hold' for k in lf_): scab=[(k[0],1. if k[1]=='hold' else 0.) for k in lf_]
    if scab:   # 左手鎖在劍鞘口
        ws=np.clip(curve([(k[0],k[1]) for k in scab],t,T if cyc else None)[:,0],0,1)[:,None]; Ws,ps,fs_=scab_wrist(HP,Dh); WL=WL*(1-ws)+Ws*ws; pole=(np.einsum('nij,j->ni',Dh,nz(N((.36,.72,-.72)))),ws)   # 手肘往後、微微往外往下
        oL=(ps,fs_,ws[:,0]) if oL is None else (nz(oL[0]*(1-ws)+ps*ws),nz(oL[1]*(1-ws)+fs_*ws),np.maximum(oL[2]*(1-ws[:,0]),ws[:,0]))
    sL=solveFree(O,'Left',WL,C['lo'],C['le'][:,0],cyc,oL,drag,pole); tl=hands('Left',sL); rep+='L[%d..%d] reach%.3f'%(tl[0].min(),tl[0].max(),max(sR['ex'].max(),sL['ex'].max()))
    if armed and ang:   # 檢查：手肘角、劍和前臂夾角
        el=np.degrees(np.arccos(np.clip((sR['u']*sR['f']).sum(1),-1,1))); bf=np.degrees(np.arccos(np.clip((np.einsum('nij,njk,k->ni',sR['Dh'],np.array([rotv(sR['tax'],x) for x in sR['gam']]),geo['Right']['b00'])*sR['f']).sum(1),-1,1))); up=DDn['Spine2'][:,:,2]; tl=np.degrees(np.arccos(np.clip(up[:,2],-1,1))); sh=np.degrees(np.arcsin(np.clip(DDn['Spine2'][:,2,0],-1,1)))
        CHK[name]=dict(elbow=180-el,wrist=bf,tilt=tl,shoulder=np.abs(sh))
    foot={}
    for s,k in (('Left','lf'),('Right','rf')):
        Du,Dl,Df_,Dt,ov,ank=leg(s,HP,Dh,C[k]); DD.update({M+s+'UpLeg':(Du,Dh),M+s+'Leg':(Dl,Du),M+s+'Foot':(Df_,Dl),M+s+'ToeBase':(Dt,Df_)}); rep+=' leg%s%.3f'%(s[0],ov.max()); foot[s]=ank
    for s,K,dflt in (('Right',rf,'grip' if armed else 'relax'),('Left',lf_,'sf' if armed else 'relax')):
        K=sorted(K or [(0,dflt)],key=lambda z:z[0])
        for bn in FI['grip']:
            if s not in bn: continue
            ys=[]; pv=None
            for a_,nm in K:
                q=FI[nm][bn]; q=-q if pv is not None and q@pv<0 else q; pv=q; ys.append((a_,q))
            DD[bn]=nz(curve(ys,t,T if cyc else None,'p'))
    if cyc:   # 首尾同一格
        for k,v in DD.items():
            if isinstance(v,tuple): v[0][-1]=v[0][0]; v[1][-1]=v[1][0]
            else: v[-1]=v[0]
        HP[-1]=HP[0]
    print('ELB',name,'左肘相對肩 x外 y後 z上',ELB[-1][1]); bake(name,DD,HP); META[name]=dict(len=n); 
    if root is not None: META[name]['root']=[round(float(x),5) for x in curve(root,t,None,'p')[:,0]]
    if info: META[name].update(info)
    if not quiet: print('MK',name,n,rep,'hipz %.3f..%.3f'%(HP[:,2].min(),HP[:,2].max()))
    return C,HP
META={}
CHK={}
FR=lambda t:np.ones(len(t))
# ---- 走跑產生器 ----
def gait(name,T,stride,duty,lift,width,bob,sway,pyaw,proll,lean,cyaw,arm,armed=False,hz=0,toeoff=48,heel=-16,flight=0,yawf=5,headp=0,ex=None,phase=0,**kw):
    n=int(round(T*FPS))+1
    def extra(t,C):
        ph=t/T; sp=stride/T   # 一個循環身體前進 stride
        for s,k,o in (('Left','lf',0.0),('Right','rf',.5)):
            sg=1 if s=='Left' else -1; p=np.mod(ph+o,1); st=p<duty; f0=stride*duty/2; q=np.clip(p/duty,0,1); w=np.clip((p-duty)/(1-duty),0,1)
            fst=f0-stride*duty*q; e=w*w*w*(w*(6*w-15)+10); vv=-stride*(1-duty); h00=2*w**3-3*w**2+1; h10=w**3-2*w**2+w; h01=1-h00; h11=w**3-w**2; fsw=h00*(-f0)+h10*vv+h01*f0+h11*vv
            pst=np.interp(q,[0,.16,.58,.80,1],[heel,0,0,toeoff*.42,toeoff]); psw=np.interp(w,[0,.18,.45,.75,1],[toeoff,toeoff*1.05,toeoff*.35,heel*.6,heel]); pit=np.where(st,pst,psw); pit=gauss(pit[:-1,None],1.6,True)[:,0]; pit=np.append(pit,pit[0])
            z=np.where(st,0,lift*np.sin(np.pi*np.clip(w,0,1))**1.0*(1-.25*w)+kw.get('kick',0)*np.sin(np.pi*np.clip(w/.72,0,1))**2); pit=pit+np.where(st,0,kw.get('kick',0)*170*np.sin(np.pi*np.clip(w/.62,0,1))**2); C[k]=np.stack([np.full(n,sg*width),np.where(st,fst,fsw),z,np.full(n,sg*yawf),pit],1)
        c=np.cos(2*np.pi*(ph)); c2=np.cos(4*np.pi*(ph-kw.get('bobph',.0))); s1=np.sin(2*np.pi*(ph))
        mid=duty/2; a=2*np.pi*(ph-mid)   # 左腳支撐中點 a=0
        C['hp']=np.stack([sway*np.cos(a),np.zeros(n)+.004*np.cos(2*a),hz+(-1 if flight else 1)*bob*np.cos(2*a)],1)
        yw=-pyaw*np.cos(2*np.pi*ph); C['hr']=np.stack([yw,np.full(n,lean*.45),proll*np.cos(a)],1); C['ch']=np.stack([cyaw*np.cos(2*np.pi*(ph-.03)),lean+1.2*np.cos(2*a-.6),-proll*.55*np.cos(a-.25)],1); C['hd']=np.stack([.18*cyaw*np.cos(2*np.pi*(ph-.05)),headp+.8*np.cos(2*a-1.0),-proll*.2*np.cos(a-.3)],1)
        arm(t,ph,C)
        if ex: ex(t,ph,C)
    r=build(name,T,[(0,{})],cyc=True,armed=armed,extra=extra,**{k:v for k,v in kw.items() if k not in ('bobph','kick')}); META[name]['speed']=stride/T; z=r[1][:-1,2]; ac=(np.roll(z,-1)-2*z+np.roll(z,1))*FPS*FPS*1.68; print('JT',name,'hip up-down %.1fcm'%(np.ptp(z)*168),'max accel %.1f m/s2'%np.abs(ac).max()); return r

# ---- 描圖工具：鍵值裡 ch＋ra＋wk 換算成世界方向；世界方向換回胸口座標（左手用）----
def _R1(c): c=N(c)[None]; return (YAW(c[:,0])@PIT(c[:,1])@ROL(c[:,2]))[0]
def toW(d):
    d=dict(d)
    if 'aw' not in d: a=_R1(d['ch'])@dirv(*d['ra'][:2])*d['ra'][2]; d['aw']=(a[0],-a[1],a[2])
    if 'bw' not in d: a=_R1(d['ch'])@dirv(d['ra'][0]+d['wk'][0],d['ra'][1]+d['wk'][1]); d['bw']=(a[0],-a[1],a[2])
    d.setdefault('ra',(0,0,.9)); return d
def lw_(ch,v,ext):   # 左手世界方向 → la
    u=_R1(ch).T@nz(N((v[0],-v[1],v[2]))); az=math.degrees(math.atan2(u[0],-u[1])); az=az+360 if az<-95 else az; return (az,math.degrees(math.asin(np.clip(u[2],-1,1))),ext)
nv=lambda *v:tuple(nz(N(v)))
def av_(v,e): u=nz(N(v)); return tuple(u*e)
