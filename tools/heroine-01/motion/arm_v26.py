# 12/25 手臂重解：劍的位置和方向不變，手腕／手肘／鎖骨照人體限制重算；前臂、上臂加扭轉骨；左手腕加慢半拍的甩動
import bpy,numpy as np,math,re,sys
from mathutils import Vector as V,Matrix,Quaternion as Q
D='D:/chengtian/1-進行中/player-trial/tripo_export_v1/'
bpy.ops.wm.open_mainfile(filepath=D+'heroine01_anim_v25m.blend')
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene; B=A.data.bones
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
N=lambda v:np.array(v,float)
# ---- 1. 扭轉骨 ----
bpy.context.view_layer.objects.active=A; bpy.ops.object.mode_set(mode='EDIT'); E=A.data.edit_bones
for s in ('Left','Right'):
    a,f,h=(E[f'mixamorig:{s}{n}'] for n in ('Arm','ForeArm','Hand'))
    for nm,par,p0,p1 in ((f'armTw_{s}',a,a.head,a.head.lerp(f.head,.5)),(f'foreTw1_{s}',f,f.head.lerp(h.head,.35),f.head.lerp(h.head,.7)),(f'foreTw2_{s}',f,f.head.lerp(h.head,.7),h.head)):
        b=E.new(nm); b.head=p0.copy(); b.tail=p1.copy(); b.parent=par; b.use_connect=False; b.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
# ---- 2. 權重：上臂近端 → armTw；前臂依距離 → foreTw1/2；手肘過渡收窄 ----
H0={b.name:N(b.head_local) for b in B}; R0={b.name:N(b.matrix_local.to_3x3()) for b in B}
sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
for o in bpy.data.objects:
    if o.type!='MESH' or not any(m.type=='ARMATURE' for m in o.modifiers): continue
    vg=o.vertex_groups; idx={g.name:g.index for g in vg}; Mw=A.matrix_world.inverted()@o.matrix_world
    if 'mixamorig:LeftArm' not in idx: continue
    for s in ('Left','Right'):
        S,El,W=(H0[f'mixamorig:{s}{n}'] for n in ('Arm','ForeArm','Hand')); u=El-S; Lu=np.linalg.norm(u); u/=Lu; f=W-El; Lf=np.linalg.norm(f); f/=Lf
        g={n:(vg.get(n) or vg.new(name=n)) for n in (f'armTw_{s}',f'foreTw1_{s}',f'foreTw2_{s}',f'silk_{s}',f'mixamorig:{s}Arm',f'mixamorig:{s}ForeArm',f'mixamorig:{s}Hand')}; nn={g[k].index:k for k in g}; cnt=0
        for v in o.data.vertices:
            w={vg[x.group].name:x.weight for x in v.groups}; arm=w.get(f'mixamorig:{s}Arm',0); fore=w.get(f'silk_{s}',0)+w.get(f'mixamorig:{s}ForeArm',0)
            if arm+fore<.01: continue
            p=N(Mw@v.co); tu=(p-S)@u/Lu; tf=(p-El)@f/Lf; rf=np.linalg.norm(p-El-f*tf*Lf); ru=np.linalg.norm(p-S-u*tu*Lu)
            tot=arm+fore
            if min(rf,ru)<.036:   # 貼著手臂的部分：手肘過渡只留前後 14%
                bis=nz(u+f); k=float(sm(((p-El)@bis/((Lu+Lf)/2)+.14)/.28)); arm2,fore2=tot*(1-k),tot*k
            else: arm2,fore2=arm,fore
            near=float(sm(1-tu/.55)); at=arm2*near*.9; arm2-=at
            tight=float(1-sm((rf-.026)/.012)); a1=float(sm((tf-.15)/.4)); a2=float(sm((tf-.6)/.35)); t2=fore2*tight*a2; t1=fore2*tight*(a1-a2 if a1>a2 else 0); rest=fore2-t1-t2
            for nme,val in ((f'mixamorig:{s}Arm',arm2),(f'armTw_{s}',at),(f'foreTw1_{s}',t1),(f'foreTw2_{s}',t2),(f'silk_{s}',rest),(f'mixamorig:{s}ForeArm',0)):
                if val>1e-4: g[nme].add([v.index],val,'REPLACE')
                elif nme in w: g[nme].remove([v.index])
            cnt+=1
        print('W26',o.name,s,cnt)
# ---- 3. 重解 ----
def fr(a,h): return np.stack([a,h,np.cross(a,h)],-1)
def rotv(ax,ang):   # Rodrigues，支援批次
    ax=nz(N(ax)); ang=np.asarray(ang)[...,None,None]; K=np.zeros(ax.shape[:-1]+(3,3)); K[...,0,1]=-ax[...,2];K[...,0,2]=ax[...,1];K[...,1,0]=ax[...,2];K[...,1,2]=-ax[...,0];K[...,2,0]=-ax[...,1];K[...,2,1]=ax[...,0]
    return np.eye(3)+np.sin(ang)*K+(1-np.cos(ang))*(K@K)
def align(a,b):
    a,b=np.broadcast_arrays(nz(N(a)),nz(N(b))); c=np.cross(a,b); s=np.linalg.norm(c,axis=-1); d=(a*b).sum(-1); alt=np.zeros_like(a); alt[...,0]=1; ax=np.where(s[...,None]>1e-6,c,np.cross(a,alt)); return rotv(ax,np.arctan2(s,d))
def quat(M): 
    M=np.asarray(M); sh=M.shape[:-2]; M=M.reshape(-1,3,3); out=np.zeros((len(M),4)); t=np.trace(M,axis1=1,axis2=2)
    c=np.stack([1+t,1+2*M[:,0,0]-t,1+2*M[:,1,1]-t,1+2*M[:,2,2]-t],1); k=c.argmax(1); s=2*np.sqrt(np.maximum(c[np.arange(len(M)),k],1e-12))
    m=M; A4=np.stack([np.stack([s*s/4,m[:,2,1]-m[:,1,2],m[:,0,2]-m[:,2,0],m[:,1,0]-m[:,0,1]],1),np.stack([m[:,2,1]-m[:,1,2],s*s/4,m[:,0,1]+m[:,1,0],m[:,0,2]+m[:,2,0]],1),np.stack([m[:,0,2]-m[:,2,0],m[:,0,1]+m[:,1,0],s*s/4,m[:,1,2]+m[:,2,1]],1),np.stack([m[:,1,0]-m[:,0,1],m[:,0,2]+m[:,2,0],m[:,1,2]+m[:,2,1],s*s/4],1)],1)
    out=A4[np.arange(len(M)),k]/s[:,None]; return nz(out).reshape(sh+(4,))
def q2m(q): return np.array([N(Q(x).to_matrix()) for x in q])
def twist(M,ax):   # 繞 ax 的扭轉角（度）
    q=quat(M); p=(q[...,1:]*ax).sum(-1); a=2*np.arctan2(p,q[...,0]); return np.degrees((a+np.pi)%(2*np.pi)-np.pi)
def gauss(x,s,cyc):
    r=int(3*s)+1; k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum(); y=np.concatenate([x[-r-1:-1],x,x[1:r+1]]) if cyc else np.concatenate([np.repeat(x[:1],r,0),x,np.repeat(x[-1:],r,0)])
    return np.stack([np.convolve(y[:,i],k,'valid') for i in range(y.shape[1])],1)
F=N((0,-1,0)); geo={}
for s in ('Left','Right'):
    p=lambda n:H0[f'mixamorig:{s}{n}']; S0,E0,W0=p('Arm'),p('ForeArm'),p('Hand'); u0,f0=nz(E0-S0),nz(W0-E0); d0=nz(p('HandMiddle1')-W0); b00=nz(p('HandIndex1')-p('HandPinky1')); med=N((-1 if s=='Left' else 1,0,0))
    pn=nz(np.cross(d0,b00)); pn=pn if pn@med>0 else -pn; geo[s]=dict(S0=S0,E0=E0,W0=W0,u0=u0,f0=f0,l1=np.linalg.norm(E0-S0),l2=np.linalg.norm(W0-E0),hu=nz(np.cross(u0,F)),hf=nz(np.cross(f0,F)),d0=d0,b00=b00,pn=pn,fl=nz(np.cross(f0,pn)),dv=nz(np.cross(f0,b00)))
gw0=H0['weapon_R']-geo['Right']['W0']
def wristcost(Dfore,Dh,g):
    R=np.swapaxes(Dfore,-1,-2)@Dh; tau=twist(R,g['f0']); T=rotv(np.broadcast_to(g['f0'],tau.shape+(3,)),np.radians(tau)); Sw=R@np.swapaxes(T,-1,-2); q=quat(Sw); q=q*np.sign(q[...,:1]+1e-12); v=2*np.degrees(np.arctan2(np.linalg.norm(q[...,1:],axis=-1),q[...,0]))[...,None]*nz(q[...,1:]); return tau,v@g['fl'],v@g['dv']
over=lambda x,l:np.maximum(np.abs(x)-l,0)
acts=['Sword_Idle','Sword_Walk','Sword_Run']+[f'Combo{i}' for i in range(1,7)]; meta=__import__('json').load(open(D+'unity_v25/combo6_meta.json')); store={}
PB=A.pose.bones
def sample(name):
    a=bpy.data.actions[name]; A.animation_data.action=a; A.animation_data.action_slot=a.slots[0]; f0,f1=map(int,a.frame_range); O=[]
    for f in range(f0,f1+1):
        sc.frame_set(f); r={}
        for n in ('mixamorig:Spine2','mixamorig:LeftShoulder','mixamorig:RightShoulder','mixamorig:RightHand','mixamorig:LeftHand','weapon_R','mixamorig:LeftArm','mixamorig:RightArm','mixamorig:LeftForeArm','mixamorig:RightForeArm','mixamorig:Hips'):
            m=PB[n].matrix; r[n]=(N(m.to_translation()),N(m.to_3x3().normalized())@R0[n].T)
        O.append(r)
    return f0,O
def clav(O,s):   # 鎖骨跟著手臂抬高、前伸
    n=f'mixamorig:{s}Shoulder'; g=geo[s]; c0=H0[n]; Ds=np.array([r[n][1] for r in O]); C=np.array([r[n][0] for r in O]); W=np.array([r[f'mixamorig:{s}Hand'][0] for r in O]); S=np.array([r[f'mixamorig:{s}Arm'][0] for r in O]); ch=np.array([r['mixamorig:Spine2'][1] for r in O])
    d=np.einsum('nji,nj->ni',ch,nz(W-S)); sg=1 if s=='Left' else -1; el=np.degrees(np.arcsin(np.clip(d[:,2],-1,1))); fw=-d[:,1]
    up=np.clip((el+35)*.24,0,24); pro=np.clip(fw*13,-9,13); x=gauss(np.stack([up,pro],1),4,False)
    Rl=rotv(np.broadcast_to(N((0,-sg,0)),(len(O),3)),np.radians(x[:,0]))@rotv(np.broadcast_to(N((0,0,-sg)),(len(O),3)),np.radians(x[:,1])); Dn=ch@Rl@np.swapaxes(ch,1,2)@Ds
    return Dn,C+np.einsum('nij,j->ni',Dn,g['S0']-c0),ch
def elbow(S,W,e,g):
    n=W-S; L=np.linalg.norm(n,axis=-1,keepdims=True); mx=(g['l1']+g['l2'])*.992; L2=np.minimum(L,mx); n=n/L; W=S+n*L2; a=(g['l1']**2-g['l2']**2+L2**2)/(2*L2); h=np.sqrt(np.maximum(g['l1']**2-a**2,0)); e=nz(e-n*(e*n).sum(-1,keepdims=True)); Ep=S+n*a+e*h; return Ep,W,nz(Ep-S),nz(W-Ep),nz(np.cross(e,n)),L-L2
PSI=np.radians(np.arange(-90,91,30)); PHI=np.radians(np.arange(0,360,15)); GAM=np.radians([10,34,52]); TILT=[(0,0)]+[(a,b) for b in (22,42) for a in range(0,360,60)]
def prefer(ch,s):   # 手肘自然朝下、略往外往後
    sg=1 if s=='Left' else -1; return nz(ch@N((sg*.55,.35,-.35))+N((0,0,-.75)))
def solveR(O,start=None,end=None,cyc=False):
    g=geo['Right']; n=len(O); Ds,S,ch=clav(O,'Right'); G=np.array([r['weapon_R'][0] for r in O]); Bd=np.array([r['weapon_R'][1]@b00R for r in O]); step=2; ks=list(range(0,n,step)); ks+= [n-1] if ks[-1]!=n-1 else []
    tax=nz(np.cross(g['b00'],g['d0'])); b0=np.array([rotv(tax,x)@g['b00'] for x in GAM]); cost=[];Qs=[];Es=[];par=[]
    ga,ph,ps,tl=(x.ravel() for x in np.meshgrid(np.arange(len(GAM)),np.arange(len(PHI)),np.arange(len(PSI)),np.arange(len(TILT)),indexing='ij')); keep=300; tdeg=np.array([b for a,b in TILT],float); mv0=gauss(np.degrees(np.arccos(np.clip((Bd[1:]*Bd[:-1]).sum(1),-1,1)))[:,None],3,False)[:,0]; mv0=np.append(mv0,mv0[-1:])
    for k in ks:
        p1=nz(np.cross(Bd[k],nz(G[k]-S[k])+N((1e-3,0,0)))); p2=np.cross(Bd[k],p1); BB=np.array([Bd[k]*math.cos(math.radians(b))+(p1*math.cos(math.radians(a))+p2*math.sin(math.radians(a)))*math.sin(math.radians(b)) for a,b in TILT])
        Dh=np.stack([rotv(np.broadcast_to(bb,(len(PHI),3)),PHI)[None]@align(b0,np.broadcast_to(bb,b0.shape))[:,None] for bb in BB])[tl,ga,ph]; W=G[k]-Dh@gw0
        nn=nz(W-S[k]); pr=prefer(ch[k],'Right'); e0=nz(pr-nn*(nn@pr)[:,None]); e=np.einsum('nij,nj->ni',rotv(nn,PSI[ps]),e0); Ep,W2,u,f,h,ex=elbow(np.broadcast_to(S[k],W.shape),W,e,g)
        Dup=fr(u,h)@fr(g['u0'],g['hu']).T; Df=fr(f,h)@fr(g['f0'],g['hf']).T; tau,fx,dv=wristcost(Df,Dh,g); tu=twist(np.swapaxes(Ds[k][None],1,2)@Dup,g['u0'])
        psd=np.degrees((PSI[ps]+np.pi)%(2*np.pi)-np.pi); loc=(Ep-O[k]['mixamorig:Spine2'][0])@ch[k]; ins=np.maximum(.075-np.linalg.norm(loc[:,:2],axis=1),0)
        c=(tau/60)**2+(over(tau,75)/8)**2+(fx/38)**2+(over(fx,55)/8)**2+(dv/22)**2+(over(dv,28)/6)**2+(psd/55)**2+(over(psd,95)/15)**2+(tu/70)**2+(over(tu,80)/12)**2+(ins/.012)**2+(ex[:,0]/.01)**2+(np.degrees(GAM[ga])/60)**2+(tdeg[tl]/16)**2*(.35 if mv0[k]>9 else 1)
        o=np.argpartition(c,keep*4)[:keep*4]; cost.append(c[o]);Qs.append(quat(Dh[o]));Es.append(Ep[o]);par.append((Dh[o],e[o],tau[o],fx[o],dv[o],psd[o],tu[o],GAM[ga[o]],BB[tl[o]]))
    def trans(qa,ea,qb,eb): 
        d=np.clip(np.abs(qa@qb.T),0,1); an=np.degrees(2*np.arccos(d)); de=np.sqrt(np.maximum((ea**2).sum(1)[:,None]+(eb**2).sum(1)[None]-2*ea@eb.T,0)); return (an/14)**2*.55+(de/.018)**2*.5
    J=cost[0].copy()
    if start is not None: J+=trans(start[0][None],start[1][None],Qs[0],Es[0]+(S[0]*0))[0]*1.5
    back=[]
    for i in range(1,len(ks)):
        mv=np.degrees(np.arccos(np.clip(Bd[ks[i]]@Bd[ks[i-1]],-1,1))); T=trans(Qs[i-1],Es[i-1],Qs[i],Es[i])/(1+(mv/14)**2); X=J[:,None]+T; b=X.argmin(0); back.append(b); J=X[b,np.arange(len(cost[i]))]+cost[i]
    if end is not None: J+=trans(end[0][None],end[1][None],Qs[-1],Es[-1])[0]*1.5
    i=int(J.argmin()); path=[i]
    for b in reversed(back): i=int(b[i]); path.append(i)
    path=path[::-1]; q=np.array([Qs[a][b] for a,b in enumerate(path)]); 
    for a in range(1,len(q)):
        if q[a]@q[a-1]<0: q[a]*=-1
    e=np.array([par[a][1][b] for a,b in enumerate(path)]); gm=np.array([par[a][7][b] for a,b in enumerate(path)]); Bt=np.array([par[a][8][b] for a,b in enumerate(path)]); rep=[tuple(int(par[a][z][b]) for z in (2,3,4,5,6)) for a,b in enumerate(path)]
    t=np.arange(n); I=lambda y:np.stack([np.interp(t,ks,y[:,c]) for c in range(y.shape[1])],1); q=nz(gauss(I(q),3.2,cyc)); e=nz(gauss(I(e),4,cyc)); gm=gauss(I(gm[:,None]),4,cyc)[:,0]; dB=gauss(I(Bt-Bd[ks]),3.5,cyc); Bn=nz(Bd+dB); devB=np.degrees(np.arccos(np.clip((Bn*Bd).sum(1),-1,1)))
    Dh=q2m(q); bl=np.array([Dh[k]@rotv(tax,gm[k])@g['b00'] for k in range(n)]); Dh=align(bl,Bn)@Dh; W=G-np.einsum('nij,j->ni',Dh,gw0); Ep,W,u,f,h,ex=elbow(S,W,e,g)
    return dict(Ds=Ds,u=u,f=f,h=h,Dh=Dh,E=Ep,gam=gm,tax=tax,ex=ex,rep=rep,devB=devB,ks=ks)
def unwind(sol):   # 收劍段如果手腕繞了一大圈 → 直接在關節角度上走最短的路
    g=geo['Right']; Df=fr(sol['f'],sol['h'])@fr(g['f0'],g['hf']).T; tau=twist(np.swapaxes(Df,1,2)@sol['Dh'],g['f0']); bad=np.where(np.abs(tau)>92)[0]
    if not len(bad): return
    a,b=max(bad[0]-9,0),min(bad[-1]+9,len(tau)-1); R=np.swapaxes(Df,1,2)@sol['Dh']; T=rotv(np.broadcast_to(g['f0'],(len(tau),3)),np.radians(tau)); qs=quat(R@np.swapaxes(T,1,2)); x=np.linspace(0,1,b-a+1); x=x*x*(3-2*x)
    qa,qb=qs[a],qs[b]; qb=-qb if qa@qb<0 else qb; q=nz(qa*(1-x)[:,None]+qb*x[:,None]); t=tau[a]*(1-x)+tau[b]*x; sol['Dh'][a:b+1]=Df[a:b+1]@q2m(q)@rotv(np.broadcast_to(g['f0'],(len(x),3)),np.radians(t)); print('   unwind',a,b,int(tau[a]),int(tau[b]))
def solveL(O,cyc=False):
    g=geo['Left']; n=len(O); Ds,S,ch=clav(O,'Left'); W=np.array([r['mixamorig:Left'+'Hand'][0] for r in O]); nn=nz(W-S); pr=np.array([prefer(c,'Left') for c in ch]); PS=np.radians(np.arange(-90,91,10)); C=[];EE=[];ee=[]
    for k in range(n):
        e0=nz(pr[k]-nn[k]*(nn[k]@pr[k])); e=rotv(np.broadcast_to(nn[k],(len(PS),3)),PS)@e0; Ep,_,u,f,h,ex=elbow(np.broadcast_to(S[k],e.shape),np.broadcast_to(W[k],e.shape),e,g); tu=twist(np.swapaxes(Ds[k][None],1,2)@(fr(u,h)@fr(g['u0'],g['hu']).T),g['u0']); loc=(Ep-O[k]['mixamorig:Spine2'][0])@ch[k]; ins=np.maximum(.075-np.linalg.norm(loc[:,:2],axis=1),0)
        C.append((np.degrees(PS)/50)**2+(tu/75)**2+(over(tu,85)/12)**2+(ins/.012)**2);EE.append(Ep);ee.append(e)
    J=C[0]; bk=[]
    for k in range(1,n):
        T=(np.linalg.norm(EE[k-1][:,None]-EE[k][None],axis=2)/.008)**2; X=J[:,None]+T; b=X.argmin(0); bk.append(b); J=X[b,np.arange(len(PS))]+C[k]
    i=int(J.argmin()); p=[i]
    for b in reversed(bk): i=int(b[i]); p.append(i)
    p=p[::-1]; e=nz(gauss(np.array([ee[k][p[k]] for k in range(n)]),5,cyc)); Ep,W,u,f,h,ex=elbow(S,W,e,g); Df=fr(f,h)@fr(g['f0'],g['hf']).T
    # 手腕：放鬆的微微後仰＋跟著速度慢半拍甩
    hip=np.array([r['mixamorig:Hips'][0] for r in O]); vel=np.gradient(W-hip*N((1,1,0)),axis=0)*60; loc=np.einsum('nji,nj->ni',Df,vel); fxT=np.clip(-(loc@g['pn'])*30,-38,34)-12; dvT=np.clip(-(loc@g['b00'])*16,-16,16); x=np.array([fxT[0],dvT[0]]); vv=np.zeros(2); out=[]; w0=2*np.pi*3.0; z=.62; T2=np.stack([fxT,dvT],1)
    for rep in range(2 if cyc else 1):
        out=[]
        for k in range(n):
            for _ in range(4): vv+=(w0*w0*(T2[k]-x)-2*z*w0*vv)/240; x=x+vv/240
            out.append(x.copy())
    out=np.array(out); tau=np.clip(-22-out[:,0]*.3,-50,30)
    Dh=Df@rotv(np.broadcast_to(g['fl'],(n,3)),np.radians(out[:,0]))@rotv(np.broadcast_to(g['dv'],(n,3)),np.radians(out[:,1]))@rotv(np.broadcast_to(g['f0'],(n,3)),np.radians(tau))
    return dict(Ds=Ds,u=u,f=f,h=h,Dh=Dh,E=Ep,ex=ex,rep=[(int(a),int(b)) for a,b in out])
b00R=geo['Right']['b00']
def write(name,f0,O,sol,s):
    g=geo[s]; act=bpy.data.actions[name]; cb=act.layers[0].strips[0].channelbags[0]; pre=f'mixamorig:{s}'
    names=[pre+'Shoulder',pre+'Arm',f'armTw_{s}',pre+'ForeArm',f'foreTw1_{s}',f'foreTw2_{s}',f'silk_{s}',pre+'Hand']+(['weapon_R'] if s=='Right' else [])
    for fc in [c for c in cb.fcurves if c.data_path.split('"')[1] in names]: cb.fcurves.remove(fc)
    n=len(O); Dup=fr(sol['u'],sol['h'])@fr(g['u0'],g['hu']).T; Df=fr(sol['f'],sol['h'])@fr(g['f0'],g['hf']).T; tu=twist(np.swapaxes(sol['Ds'],1,2)@Dup,g['u0']); tau=twist(np.swapaxes(Df,1,2)@sol['Dh'],g['f0'])
    ro=lambda D,ax,a:D@rotv(np.broadcast_to(ax,(n,3)),np.radians(a)); ch=np.array([r['mixamorig:Spine2'][1] for r in O])
    DD={pre+'Shoulder':(sol['Ds'],ch),pre+'Arm':(Dup,sol['Ds']),f'armTw_{s}':(ro(Dup,g['u0'],-tu*.7),Dup),pre+'ForeArm':(Df,Dup),f'foreTw1_{s}':(ro(Df,g['f0'],tau*.38),Df),f'foreTw2_{s}':(ro(Df,g['f0'],tau*.8),Df),f'silk_{s}':(Df,Df),pre+'Hand':(sol['Dh'],Df)}
    if s=='Right': DD['weapon_R']=(sol['Dh']@np.array([rotv(sol['tax'],x) for x in sol['gam']]),sol['Dh'])
    for bn,(Dc,Dp) in DD.items():
        R=R0[bn]; L=np.einsum('ji,njk,nkl,lm->nim',R,np.swapaxes(Dp,1,2),Dc,R); q=quat(L)
        for k in range(1,n):
            if q[k]@q[k-1]<0: q[k]*=-1
        PB[bn].rotation_mode='QUATERNION'
        for c in range(4):
            fc=cb.fcurves.new(f'pose.bones["{bn}"].rotation_quaternion',index=c); fc.keyframe_points.add(n); co=np.empty(n*2); co[::2]=np.arange(f0,f0+n); co[1::2]=q[:,c]; fc.keyframe_points.foreach_set('co',co); fc.update()
    return tau,tu
prev=None; idle=None
for nm in acts:
    f0,O=sample(nm); cyc=nm.startswith('Sword'); st=en=None
    if nm.startswith('Combo'):
        i=int(nm[-1]); en=idle; st=idle if i==1 else prev
    r=solveR(O,st,en if nm.startswith('Combo') else idle,cyc); unwind(r); l=solveL(O,cyc); qh=quat(r['Dh'])
    if nm=='Sword_Idle': idle=(qh[0],r['E'][0])
    if nm.startswith('Combo'): c=min(int(meta[nm]['cancel']),len(O))-1 if nm in meta else len(O)//2; prev=(qh[c],r['E'][c])
    tR=write(nm,f0,O,r,'Right'); tL=write(nm,f0,O,l,'Left')
    rp=np.array(r['rep']); bad=[(int(a),int(t)) for a,t in enumerate(tR[0]) if abs(t)>95]; print('   blade off max%.0f mean%.0f'%(r['devB'].max(),r['devB'].mean()),'bad twist frames',len(bad),bad[::4]); print('S26',nm,'R twist[%d..%d] flex[%d..%d] dev[%d..%d] swivel[%d..%d] upperroll[%d..%d] reach%.3f gam%d'%(tR[0].min(),tR[0].max(),*sum(([rp[:,j].min(),rp[:,j].max()] for j in (1,2,3,4)),[]),r['ex'].max(),np.degrees(r['gam'].max())),'| L twist[%d..%d] flex[%d..%d] roll[%d..%d]'%(tL[0].min(),tL[0].max(),min(x[0] for x in l['rep']),max(x[0] for x in l['rep']),tL[1].min(),tL[1].max()))
# ---- 驗證：劍尖誤差 ----
A.animation_data.action=None
for pb in PB: pb.matrix_basis.identity()
bpy.ops.wm.save_as_mainfile(filepath=D+'heroine01_anim_v26m.blend'); print('S26 saved')
